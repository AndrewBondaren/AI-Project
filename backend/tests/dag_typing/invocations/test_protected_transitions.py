import asyncio
import unittest
from dataclasses import dataclass, replace
from typing import cast
from unittest.mock import AsyncMock, patch

from app.application.engine.contracts.executionBindings import ResolveResult
from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import Call, CallGroup, Complete, Dispatch
from app.application.engine.contracts.invocation.resumeEvent import CallCancelled, CallRuntimeFailure, CallSuccess
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.protectedResponse import ProtectedResponse
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.dataModel.engine.dag.identity import CallKey, NodeId, PlanRevision
from app.dataModel.engine.dag.invocations.policy import IDENTITY_REQUIRED_BY_DEFAULT
from app.dataModel.engine.dag.invocations.record import InvocationSlot, InvocationStatus
from tests.dag_typing.fixtures import TestNodeError
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION, compiled, dispatched
from tests.dag_typing.invocations.test_world_calls import (
    TRANSFORM, Count, Group, Left, Merge, Payload, Pipeline, Right, Source, Text, Transform, TransformRequest,
    TransformResult, runtime,
)


class Slotted(Payload):
    __slots__ = ("source",)
    count: int


class Inherited(Slotted):
    pass


class Nested(Payload):
    item: Inherited


class ProtectedTransitionTests(unittest.IsolatedAsyncioTestCase):
    async def test_unfinished_call_cannot_be_restored_as_cancelled(self):
        coordinator, proof, parent, child, _ = dispatched()
        child.status = InvocationStatus.CANCELLED
        with self.assertRaises(RestoreFailure):
            await CheckpointCodec.restore(CheckpointCodec.encode(coordinator.graph), coordinator.plan, protected=proof)
        with self.assertRaises(RestoreFailure):
            coordinator.ready()
        self.assertIs(parent.status, InvocationStatus.WAITING_CALLS)
        self.assertEqual(parent.step_index, 0)

    async def test_empty_return_binds_variant_and_attempt_before_resume(self):
        for cancelled in (True, False):
            with self.subTest(cancelled=cancelled):
                coordinator, proof, parent, child, target = dispatched()
                identity = child.identity()
                coordinator.finish(child, identity, StepEffect(cancelled=cancelled))
                status = child.status
                coordinator.ready()
                graph = coordinator.graph
                valid = CheckpointCodec.encode(graph)
                restored = await CheckpointCodec.restore(valid, coordinator.plan, protected=proof)
                resumed = InvocationCoordinator(coordinator.plan, restored, 10, protected=proof)
                root, = resumed.ready()
                resumed.begin(root)
                expected = CallCancelled() if cancelled else CallRuntimeFailure(identity)
                self.assertEqual(resumed.event(root).get(CallKey("child"), target), expected)

                def reject():
                    with self.assertRaises(RestoreFailure):
                        CheckpointCodec.decode(CheckpointCodec.encode(graph), coordinator.plan, protected=proof)
                    with self.assertRaises(RestoreFailure):
                        coordinator.event(parent)

                child.status = InvocationStatus.FAILED if cancelled else InvocationStatus.CANCELLED
                reject()
                child.status = InvocationStatus.RUNNING
                reject()
                child.status = status
                child.attempt_counter += 1
                reject()
                child.attempt_counter -= 1
                child.plan_revision = PlanRevision("other")
                reject()

    async def test_dependency_failure_has_a_verified_runtime_return(self):
        built = runtime(entry=Group, diamond=True)
        assert isinstance(built, tuple)
        _, plan = built
        proof = ProtectedValues(EXECUTION, FORMAT)
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 20, Payload(), protected=proof)
        graph = coordinator.graph
        parent = graph.records[graph.root]
        coordinator.begin(parent)
        step = await Group().start(Payload())
        coordinator.accept(parent, step)
        for record in coordinator.ready():
            coordinator.begin(record)
            coordinator.finish(record, record.identity(), StepEffect(cancelled=True))
        self.assertEqual(coordinator.ready(), (parent,))
        restored = await CheckpointCodec.restore(CheckpointCodec.encode(graph), plan, protected=proof)
        resumed = InvocationCoordinator(plan, restored, 20, protected=proof)
        event = resumed.event(restored.records[restored.root])
        for request in step.requests:
            child = next(r for r in graph.records.values() if r.call_key == request.key)
            self.assertEqual(child.diagnostics[-1].level, 3)
            self.assertEqual(event.get(request.key, TRANSFORM), CallRuntimeFailure(child.identity()))

    async def test_ordinary_call_keeps_checkpoint_on_state_codec_failure(self):
        _, plan = compiled(Group)
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 10, Payload())
        graph = coordinator.graph
        parent = graph.records[graph.root]
        coordinator.begin(parent)
        step = await Group().start(Payload())
        before = CheckpointCodec.encode(graph)
        with patch.object(Payload, "model_dump_json", side_effect=ValueError("bad state")):
            with self.assertRaisesRegex(ValueError, "bad state"):
                coordinator.accept(parent, step)
        self.assertEqual(CheckpointCodec.encode(graph), before)

    async def test_replay_rejects_changed_waiting_revision_before_dispatch_or_join(self):
        _, plan = compiled(Group)
        for live in (False, True):
            with self.subTest(live=live):
                coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 10, Payload(), live,
                                                           protected=ProtectedValues(EXECUTION, FORMAT))
                graph = coordinator.graph
                parent = graph.records[graph.root]
                coordinator.begin(parent)
                first = await Group().start(Payload())
                coordinator.accept(parent, first)
                parent.plan_revision = PlanRevision("other")
                before = CheckpointCodec.encode(graph)
                with self.assertRaises(RestoreFailure):
                    coordinator.accept(parent, await Group().start(Payload()))
                with self.assertRaises(RestoreFailure):
                    coordinator.ready()
                self.assertEqual(CheckpointCodec.encode(graph), before)
                parent.plan_revision = REVISION
                self.assertEqual(len(coordinator.ready()), len(first.requests))
                if live:
                    self.assertIs(coordinator.payload(parent, InvocationSlot.CONTINUATION, Payload), first.state)

    async def test_group_replay_preserves_admitted_objects_through_resume(self):
        executor, plan = compiled(Group)
        for live in (False, True):
            with self.subTest(live=live):
                proof = ProtectedValues(EXECUTION, FORMAT)
                coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 10, Payload(),
                                                           live, protected=proof)
                graph = coordinator.graph
                parent = graph.records[graph.root]
                coordinator.begin(parent)
                first = await Group().start(Payload())
                replay = await Group().start(Payload())
                self.assertIsNot(first.state, replay.state)
                coordinator.accept(parent, first)
                saved = CheckpointCodec.encode(graph)
                last = replay.requests[-1]
                changed = replace(last, input=TransformRequest(operation="count", value="different"))
                with self.assertRaises(ValueError):
                    coordinator.accept(parent, replace(replay, requests=(*replay.requests[:-1], changed)))
                self.assertEqual(CheckpointCodec.encode(graph), saved)
                coordinator.accept(parent, replay)
                self.assertEqual(CheckpointCodec.encode(graph), saved)
                children = coordinator.ready()
                self.assertEqual(len(children), len(first.requests))
                for child in children:
                    request = next(r for r in first.requests if r.key == child.call_key)
                    if live:
                        self.assertIs(coordinator.payload(child, InvocationSlot.INPUT, TransformRequest), request.input)
                    coordinator.begin(child)
                    effect = await executor._invocation_step(coordinator, child)
                    coordinator.finish(child, child.identity(), effect)
                self.assertEqual(coordinator.ready(), (parent,))
                cancelled = next(r for r in children if r.status == InvocationStatus.CANCELLED)
                coordinator.begin(parent)
                with patch.object(Group, "resume", wraps=Group().resume) as resume:
                    cancelled.status = InvocationStatus.FAILED
                    with self.assertRaises(RestoreFailure):
                        await executor._invocation_step(coordinator, parent)
                    resume.assert_not_called()
                    cancelled.status = InvocationStatus.CANCELLED
                    effect = await executor._invocation_step(coordinator, parent)
                    resume.assert_awaited_once()
                    if live:
                        assert resume.await_args is not None
                        self.assertIs(resume.await_args.args[0], first.state)
                self.assertEqual(effect.step, Complete(Text(text="joined")))
                self.assertTrue(all(child.attempt_counter == 1 for child in children))


class ProtectedContinuationTests(unittest.IsolatedAsyncioTestCase):
    def test_continuation_only_receives_the_matching_step(self):
        coordinator, evidence, parent, first, target = dispatched()
        key = CallKey("child")
        coordinator.finish(first, first.identity(), StepEffect(step=Complete(TransformResult(Count(value=111)))))
        coordinator.ready()
        coordinator.begin(parent)
        step = Call(key, target, TransformRequest(operation="count", value="second"), Payload())
        coordinator.finish(parent, parent.identity(), StepEffect(step=step))
        second, = coordinator.ready()
        coordinator.begin(second)
        coordinator.finish(second, second.identity(), StepEffect(step=Complete(TransformResult(Count(value=222)))))
        coordinator.ready()
        self.assertEqual(parent.step_index, 2)
        graph = coordinator.graph
        valid = CheckpointCodec.encode(graph)
        for changed in (1, 3):
            with self.subTest(step=changed):
                parent.step_index = changed
                with self.assertRaises(RestoreFailure):
                    CheckpointCodec.decode(CheckpointCodec.encode(graph), coordinator.plan, protected=evidence)
                with self.assertRaises(RestoreFailure):
                    coordinator.event(parent)
        restored = CheckpointCodec.decode(valid, coordinator.plan, protected=evidence)
        resumed = InvocationCoordinator(coordinator.plan, restored, 10, protected=evidence)
        root, = resumed.ready()
        resumed.begin(root)
        result = resumed.event(root).get(key, target)
        self.assertEqual(result, CallSuccess(TransformResult(Count(value=222))))

    def test_hidden_slots_are_rejected_before_serialization(self):
        item = Inherited(count=1)
        object.__setattr__(item, "source", "original")
        nested = Nested(item=item)
        with patch("app.application.engine.runtime.invocations.protectedResponse.response_codec") as codec:
            with self.assertRaisesRegex(ValueError, "slot"):
                ProtectedResponse.encode(EXECUTION, ResolveResult(True, nested), Nested, FORMAT)
            codec.assert_not_called()

    async def test_identity_policy_cannot_be_changed_or_recovered_without_live_values(self):
        _, plan = compiled()
        for required in (False, True):
            with self.subTest(required=required):
                evidence = ProtectedValues(EXECUTION, FORMAT)
                original = Payload()
                coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, original,
                                                           required, protected=evidence)
                graph = coordinator.graph
                root = graph.records[graph.root]
                coordinator.begin(root)
                graph.identity_required = not required
                with self.assertRaises(RestoreFailure):
                    await CheckpointCodec.restore(CheckpointCodec.encode(graph), plan, protected=evidence)
                with self.assertRaises(RestoreFailure):
                    InvocationCoordinator(plan, graph, 10, protected=evidence)
                with self.assertRaises(RestoreFailure):
                    coordinator.payload(root, InvocationSlot.INPUT, Payload)
                graph.identity_required = required
                if required:
                    with self.assertRaises(RestoreFailure):
                        await CheckpointCodec.restore(CheckpointCodec.encode(graph), plan, protected=evidence)
                    with self.assertRaises(RestoreFailure):
                        InvocationCoordinator(plan, graph, 10, protected=evidence)
                    self.assertIs(coordinator.payload(root, InvocationSlot.INPUT, Payload), original)
                self.assertIs(root.status, InvocationStatus.RUNNING)

    async def test_prepare_failures_use_runner_channels_before_execute_or_start(self):
        executor, plan = compiled()
        for node, method in ((Transform, "execute"), (Pipeline, "start")):
            for error in (ValueError("private"), asyncio.CancelledError()):
                with self.subTest(node=node.id, failure=type(error)):
                    coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, node.id, 10, None,
                                                               protected=ProtectedValues(EXECUTION, FORMAT))
                    record = coordinator.graph.records[coordinator.graph.root]
                    coordinator.begin(record)
                    with patch.object(node, "prepare_input", AsyncMock(side_effect=error)), patch.object(node, method) as run:
                        effect = await executor._invocation_step(coordinator, record)
                        run.assert_not_called()
                    self.assertIsNone(record.input)
                    self.assertEqual(effect.cancelled, isinstance(error, asyncio.CancelledError))
                    if not effect.cancelled:
                        diagnostic, = effect.diagnostics
                        self.assertIn("ValueError", diagnostic.message)
                        self.assertNotIn("private", diagnostic.message)

    async def test_prepared_input_must_survive_codec_before_user_code(self):
        executor, plan = compiled()
        request = TransformRequest(operation="count", value="original")
        for node, method, value, wire in (
            (Transform, "execute", request, request.model_dump_json().replace("original", "changed")),
            (Pipeline, "start", Payload(), request.model_dump_json()),
        ):
            with self.subTest(node=node.id):
                evidence = ProtectedValues(EXECUTION, FORMAT)
                coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, node.id, 10, None,
                                                           protected=evidence)
                record = coordinator.graph.records[coordinator.graph.root]
                coordinator.begin(record)
                with (patch.object(node, "prepare_input", AsyncMock(return_value=value)),
                      patch.object(type(value), "model_dump_json", return_value=wire) as codec,
                      patch.object(node, method) as run):
                    effect = await executor._invocation_step(coordinator, record)
                    codec.assert_called_once_with(round_trip=True)
                    run.assert_not_called()
                self.assertIsNone(record.input)
                self.assertIsNone(effect.prepared)
                self.assertIsNone(effect.step)
                self.assertTrue(effect.diagnostics)
                evidence.check_graph(coordinator.graph)

    async def test_declared_prepare_error_keeps_its_type(self):
        executor, plan = compiled()
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Transform.id, 10, None,
                                                   protected=ProtectedValues(EXECUTION, FORMAT))
        record = coordinator.graph.records[coordinator.graph.root]
        coordinator.begin(record)
        error = TestNodeError(item_id=7)
        with patch.object(Transform, "prepare_input", AsyncMock(side_effect=PythonNodeError(error))):
            effect = await executor._invocation_step(coordinator, record)
        self.assertIs(effect.error, error)
        coordinator.finish(record, record.identity(), effect)
        self.assertEqual(coordinator.payload(record, InvocationSlot.TERMINAL, TestNodeError), error)


class DispatchBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_prerequisite_retains_each_original_input(self):
        built = runtime(entry=Group, diamond=True)
        assert isinstance(built, tuple)
        _, plan = built
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 20, Payload(),
                                                       True, protected=proof)
            graph = coordinator.graph
            parent = graph.records[graph.root]
            coordinator.begin(parent)
            step = await Group().start(Payload())
            coordinator.accept(parent, step)
            for record in coordinator.ready():
                coordinator.begin(record)
                coordinator.finish(record, record.identity(), StepEffect(cancelled=True))
            self.assertEqual(coordinator.ready(), (parent,))
            for request in step.requests:
                child = next(r for r in graph.records.values() if r.call_key == request.key)
                self.assertIs(child.status, InvocationStatus.FAILED)
                self.assertIs(coordinator.payload(child, InvocationSlot.INPUT, TransformRequest), request.input)

    def test_detached_record_cannot_move_a_live_address(self):
        _, plan = compiled()
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            original = Payload()
            coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, original,
                                                       True, protected=proof)
            graph = coordinator.graph
            root = graph.records[graph.root]
            with self.assertRaises(RestoreFailure):
                coordinator.begin(root.model_copy())
            coordinator.begin(root)
            with self.assertRaises(RestoreFailure):
                coordinator.finish(root.model_copy(), root.identity(), StepEffect(cancelled=True))
            self.assertIs(coordinator.payload(root, InvocationSlot.INPUT, Payload), original)
            coordinator.finish(root, root.identity(), StepEffect(cancelled=True))
            self.assertIs(root.status, InvocationStatus.CANCELLED)

    async def test_group_shape_is_checked_before_publication(self):
        class UncheckedGroup(CallGroup[Payload]):
            def __post_init__(self) -> None:
                pass

        class UncheckedRequest(Dispatch):
            def __post_init__(self) -> None:
                pass

        _, plan = compiled(Group)
        step = await Group().start(Payload())
        request = step.requests[0]
        for evidence in (None, ProtectedValues(EXECUTION, FORMAT)):
            coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=evidence)
            graph = coordinator.graph
            parent = graph.records[graph.root]
            coordinator.begin(parent)
            before = CheckpointCodec.encode(graph)
            for requests in ((), (request, request)):
                with self.assertRaisesRegex(ValueError, "distinct keys"):
                    coordinator.accept(parent, UncheckedGroup(requests, step.state))
                self.assertEqual(CheckpointCodec.encode(graph), before)
                self.assertFalse(coordinator.ready())
            invalid = UncheckedRequest(CallKey(""), request.target, request.input)
            with self.assertRaises(ValueError):
                coordinator.accept(parent, UncheckedGroup((invalid,), step.state))
            self.assertEqual(CheckpointCodec.encode(graph), before)
            coordinator.accept(parent, step)
            await CheckpointCodec.restore(CheckpointCodec.encode(graph), plan, protected=evidence)

    async def test_limit_accounts_for_invocations_already_in_checkpoint(self):
        executor, plan = compiled(Group)
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload())
        graph = coordinator.graph
        parent = graph.records[graph.root]
        coordinator.begin(parent)
        coordinator.accept(parent, await Group().start(Payload()))
        used = len(graph.records)
        with self.assertRaisesRegex(ValueError, "limit"):
            coordinator.limit = used - 1
        self.assertEqual(coordinator.limit, used)
        store = MemoryExecutionStore()
        before = CheckpointCodec.encode(graph)
        await store.create(EXECUTION, before)
        with patch.object(executor, "_invocation_step", side_effect=AssertionError("unexpected start")) as run:
            with self.assertRaisesRegex(ValueError, "limit"):
                await executor.run_invocation(plan, EXECUTION, Group.id, REVISION, store,
                                              owner="small", workers=1, invocation_limit=used - 1)
            run.assert_not_called()
        self.assertEqual((await store.load(EXECUTION)).blob, before)
        result = await executor.run_invocation(plan, EXECUTION, Group.id, REVISION, store,
                                               owner="exact", workers=1, invocation_limit=used)
        self.assertIs(result.status, InvocationStatus.SUCCEEDED)

    async def test_invalid_limit_precedes_claim_and_does_not_consume_proof(self):
        executor, plan = compiled()
        store = MemoryExecutionStore()
        existing = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, Payload())
        self.assertIs(existing.graph.identity_required, IDENTITY_REQUIRED_BY_DEFAULT)
        self.assertIs(InvocationOptions(store, 1, 10).identity_required, existing.graph.identity_required)
        await store.create(EXECUTION, CheckpointCodec.encode(existing.graph))
        for invalid in (True, False, 0, -1, 1.0, 1.5, float("nan"), float("inf"), "2"):
            with self.subTest(invalid=invalid), patch.object(store, "load") as load, patch.object(store, "claim") as claim:
                limit = cast(int, invalid)
                evidence = ProtectedValues(EXECUTION, FORMAT)
                with self.assertRaises(ValueError):
                    InvocationOptions(store, 1, limit)
                with self.assertRaises(ValueError):
                    InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, limit, None, protected=evidence)
                with self.assertRaises(ValueError):
                    InvocationCoordinator(plan, existing.graph, limit)
                with self.assertRaises(ValueError):
                    existing.limit = limit
                self.assertEqual(existing.limit, 10)
                with self.assertRaises(ValueError):
                    await executor.run_invocation(plan, EXECUTION, Pipeline.id, REVISION, store,
                                                  owner="test", workers=1, invocation_limit=limit)
                load.assert_not_called()
                claim.assert_not_called()
                InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, None, protected=evidence)

    def test_stale_live_address_rejected_before_attempt(self):
        _, plan = compiled()
        original = Payload()
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, original, True)
        graph = coordinator.graph
        root = graph.records[graph.root]
        root.plan_revision = PlanRevision("other")
        before = CheckpointCodec.encode(graph)
        with self.assertRaises(RestoreFailure):
            coordinator.begin(root)
        self.assertEqual(CheckpointCodec.encode(graph), before)
        root.plan_revision = REVISION
        coordinator.begin(root)
        self.assertIs(coordinator.payload(root, InvocationSlot.INPUT, Payload), original)

    async def test_invocation_diagnostics_follow_dependency_levels(self):
        @dataclass(frozen=True, kw_only=True)
        class DependentPipeline(Pipeline):
            deps: tuple[NodeId, ...] = (Merge.id,)

        for entry in (Group, DependentPipeline):
            built = runtime(entry=entry, diamond=True)
            assert isinstance(built, tuple)
            executor, plan = built
            coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, entry.id, 20, None)
            graph = coordinator.graph
            root = graph.records[graph.root]
            if entry is Group:
                coordinator.begin(root)
                coordinator.accept(root, await Group().start(Payload()))
            else:
                self.assertEqual(plan.pre_llm_levels[-1], (entry.id,))
            expected = {Source.id: 0, Left.id: 1, Right.id: 1, Merge.id: 2,
                        Transform.id if entry is Group else entry.id: 3}
            seen: set[NodeId] = set()
            with patch.object(DependentPipeline, "prepare_input", AsyncMock(side_effect=ValueError("refused"))):
                while ready := coordinator.ready():
                    for record in ready:
                        if record is root and entry is Group:
                            continue
                        coordinator.begin(record)
                        effect = await executor._invocation_step(coordinator, record)
                        diagnostic, = effect.diagnostics
                        self.assertEqual(diagnostic.level, expected[record.node_id])
                        seen.add(record.node_id)
                        coordinator.finish(record, record.identity(), effect)
                    if root in ready:
                        break
            self.assertEqual(seen, set(expected))

    async def test_unfinished_group_cannot_advance_the_caller(self):
        for status in (InvocationStatus.READY, InvocationStatus.RUNNING):
            with self.subTest(status=status):
                coordinator, proof, parent, child, _ = dispatched()
                self.assertIs(child.status, InvocationStatus.RUNNING)
                parent.status = status
                parent.step_index += 1
                before = CheckpointCodec.encode(coordinator.graph)
                with self.assertRaises(RestoreFailure):
                    await CheckpointCodec.restore(before, coordinator.plan, protected=proof)
                with self.assertRaises(RestoreFailure):
                    coordinator.ready()
                with self.assertRaises(RestoreFailure):
                    coordinator.begin(parent)
                self.assertEqual(CheckpointCodec.encode(coordinator.graph), before)

    async def test_direct_group_limit_failure_leaves_no_partial_dispatch(self):
        _, plan = compiled(Group)
        for live in (False, True):
            for evidence in (None, ProtectedValues(EXECUTION, FORMAT)):
                with self.subTest(live=live, protected=evidence is not None):
                    original = Payload()
                    coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 2, original,
                                                               live, protected=evidence)
                    graph = coordinator.graph
                    parent = graph.records[graph.root]
                    coordinator.begin(parent)
                    step = await Group().start(original)
                    before = CheckpointCodec.encode(graph)
                    with self.assertRaisesRegex(ValueError, "limit"):
                        coordinator.accept(parent, step)
                    self.assertEqual(CheckpointCodec.encode(graph), before)
                    self.assertFalse(coordinator.ready())
                    coordinator.limit = 4
                    coordinator.accept(parent, step)
                    accepted = CheckpointCodec.encode(graph)
                    coordinator.accept(parent, step)
                    self.assertEqual(CheckpointCodec.encode(graph), accepted)
                    self.assertEqual(len(coordinator.ready()), 3)
                    if live:
                        self.assertIs(coordinator.payload(parent, InvocationSlot.INPUT, Payload), original)

    async def test_failed_group_never_publishes_partial_state_and_can_be_retried(self):
        _, plan = compiled(Group)
        for live in (False, True):
            for evidence in (None, ProtectedValues(EXECUTION, FORMAT)):
                coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 10, None,
                                                           live, protected=evidence)
                graph = coordinator.graph
                parent = graph.records[graph.root]
                coordinator.begin(parent)
                prepared = Payload()
                effect = StepEffect(step=await Group().start(prepared), prepared=prepared)
                before = CheckpointCodec.encode(graph)
                encode = TransformRequest.model_dump_json
                observed: list[bytes] = []

                def lossy(value: TransformRequest, *, round_trip: bool) -> str:
                    observed.append(CheckpointCodec.encode(graph))
                    if evidence is None and len(observed) == 2:
                        raise ValueError("codec refused")
                    return encode(value, round_trip=round_trip).replace("cancelled", "changed")

                with patch.object(TransformRequest, "model_dump_json", lossy):
                    with self.assertRaisesRegex(ValueError, "codec refused" if evidence is None else "codec changed"):
                        coordinator.finish(parent, parent.identity(), effect)
                self.assertEqual(observed, [before, before])
                self.assertEqual(CheckpointCodec.encode(graph), before)
                self.assertFalse(coordinator.ready())
                coordinator.finish(parent, parent.identity(), effect)
                self.assertIs(parent.status, InvocationStatus.WAITING_CALLS)
                if live:
                    self.assertIs(coordinator.payload(parent, InvocationSlot.INPUT, Payload), prepared)
                children = coordinator.ready()
                self.assertEqual(len(children), 3)
                for child in children:
                    value = coordinator.payload(child, InvocationSlot.INPUT, TransformRequest)
                    self.assertEqual(value.value, child.call_key)
