import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from app.application.engine.contracts.executionBindings import ResolveResult
from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import Call, Complete
from app.application.engine.contracts.invocation.resumeEvent import CallSuccess
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.protectedResponse import ProtectedResponse
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.dataModel.engine.dag.identity import CallKey
from app.dataModel.engine.dag.invocations.record import InvocationSlot, InvocationStatus
from tests.dag_typing.fixtures import TestNodeError
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION, compiled, dispatched
from tests.dag_typing.invocations.test_world_calls import (
    Count, Group, Payload, Pipeline, Transform, TransformRequest, TransformResult,
)


class Slotted(Payload):
    __slots__ = ("source",)
    count: int


class Inherited(Slotted):
    pass


class Nested(Payload):
    item: Inherited


class ProtectedTransitionTests(unittest.IsolatedAsyncioTestCase):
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

    async def test_direct_group_limit_failure_leaves_no_partial_dispatch(self):
        _, plan = compiled(Group)
        evidence = ProtectedValues(EXECUTION, FORMAT)
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 2, Payload(),
                                                   protected=evidence)
        graph = coordinator.graph
        parent = graph.records[graph.root]
        coordinator.begin(parent)
        step = await Group().start(Payload())
        before = CheckpointCodec.encode(graph)
        with self.assertRaisesRegex(ValueError, "limit"):
            coordinator.accept(parent, step)
        self.assertEqual(CheckpointCodec.encode(graph), before)
        evidence.check_graph(graph)
        coordinator.limit = 4
        coordinator.accept(parent, step)
        accepted = CheckpointCodec.encode(graph)
        coordinator.accept(parent, step)
        self.assertEqual(CheckpointCodec.encode(graph), accepted)
        self.assertEqual(len(coordinator.ready()), 3)

    async def test_failed_group_never_publishes_partial_state_and_can_be_retried(self):
        _, plan = compiled(Group)
        for live in (False, True):
            with self.subTest(live=live):
                evidence = ProtectedValues(EXECUTION, FORMAT)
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
                    return encode(value, round_trip=round_trip).replace("cancelled", "changed")

                with patch.object(TransformRequest, "model_dump_json", lossy):
                    with self.assertRaisesRegex(ValueError, "codec changed"):
                        coordinator.finish(parent, parent.identity(), effect)
                self.assertEqual(observed, [before, before])
                self.assertEqual(CheckpointCodec.encode(graph), before)
                self.assertFalse(coordinator.ready())
                evidence.check_graph(graph)
                coordinator.finish(parent, parent.identity(), effect)
                self.assertIs(parent.status, InvocationStatus.WAITING_CALLS)
                if live:
                    self.assertIs(coordinator.payload(parent, InvocationSlot.INPUT, Payload), prepared)
                children = coordinator.ready()
                self.assertEqual(len(children), 3)
                for child in children:
                    value = coordinator.payload(child, InvocationSlot.INPUT, TransformRequest)
                    self.assertEqual(value.value, child.call_key)
