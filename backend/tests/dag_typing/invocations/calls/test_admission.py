"""CALL admission and recovery through the real scheduler and checkpoint codec."""

import json
import unittest
from dataclasses import replace
from typing import Never
from unittest.mock import AsyncMock, patch

from pydantic import BaseModel

from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import Claim, RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import (
    Call, CallGroup, Complete, RequestIndex, SuspendedCall,
)
from app.application.engine.repair.repairMode import RepairMode
from app.application.engine.runtime.execution.llm.llmRequest import LLMExecutionOptions
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.validation.transactionStepIssue import StepCheck
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.diagnostics import ExecutionDiagnostic, ExecutionEventCode, ExecutionSeverity
from app.dataModel.engine.dag.executionPhase import ExecutionPhase
from app.dataModel.engine.dag.identity import CallKey, ExecutionId, WaitId, pass_plan_instance
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from app.dataModel.engine.dag.records import DependencyRead, DomainReadEvidence
from app.dataModel.engine.dag.invocations.record import (
    InvocationGraph, ExecutionCheckpointStatus, InvocationSlot, InvocationStatus,
)
from tests.dag_typing.invocations import test_input_wait as waits, test_world_calls as world
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION, compiled
from tests.dag_typing.invocations.test_world_calls import (
    TRANSFORM, Crash, Group, Payload, PipelineHooks, Text, Transform, TransformRequest, runtime,
)


class PauseAfterCall(MemoryExecutionStore):
    paused = False

    async def checkpoint(self, claim: Claim, revision: int, status: ExecutionCheckpointStatus, blob: bytes) -> int:
        saved = await super().checkpoint(claim, revision, status, blob)
        if status == InvocationStatus.WAITING_CALLS and not self.paused:
            self.paused = True
            raise Crash
        return saved


class RecoveryAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_continuation_after_join_never_restarts_group(self):
        executor, plan = compiled(Group)
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
            root = owner.graph.records[owner.graph.root]
            owner.begin(root)
            owner.accept(root, await Group().start(Payload()))
            for child in owner.ready():
                owner.begin(child)
                owner.finish(child, child.identity(), await executor._invocation_step(owner, child))
            self.assertEqual(owner.ready(), (root,))
            good = CheckpointCodec.encode(owner.graph)
            CheckpointCodec.decode(good, plan, protected=proof)
            root.continuation = None
            original_binding = root.state_contract
            for status in (InvocationStatus.READY, InvocationStatus.RUNNING):
                root.status = status
                for binding in (original_binding, None):
                    root.state_contract = binding
                    blob = CheckpointCodec.encode(owner.graph)
                    with self.assertRaises(RestoreFailure):
                        CheckpointCodec.decode(blob, plan, protected=proof)
                    store = MemoryExecutionStore()
                    await store.create(EXECUTION, blob)
                    before = await store.load(EXECUTION)
                    with patch.object(Group, "start") as start, self.assertRaises(RestoreFailure):
                        await executor.run_invocation(plan, EXECUTION, Group.id, REVISION, store,
                                                      owner="reopen", workers=1, invocation_limit=8)
                    start.assert_not_called()
                    self.assertEqual(await store.load(EXECUTION), before)
            self.assertEqual(len(owner.graph.records), 4)

    async def test_input_capacity_precedes_claim_and_receipt(self):
        store = MemoryExecutionStore()
        session = waits.Session("a")
        engine = runtime(store=store, counter=waits.Ask, counter_wait=waits.CHOICE, interaction=session)
        assert not isinstance(engine, tuple)
        await engine.run(EXECUTION, TaskType.INTENT_DETECTION, max_passes=1, options=waits.OPTIONS)
        before = await store.load(EXECUTION)
        self.assertEqual(len(InvocationGraph.model_validate_json(before.blob).records), 2)
        request = waits.ResumeInput[world.Count](wait_id=WaitId("pick"), request_id="first",
                                                 expected_revision=3, payload=world.Count(value=7))
        options = InvocationOptions(store, 1, 1, interaction=session)
        with patch.object(world, "InvocationOptions", return_value=options):
            limited = runtime(store=store, counter=waits.Ask, counter_wait=waits.CHOICE, interaction=session)
        assert not isinstance(limited, tuple)
        with patch.object(store, "claim") as claim, patch.object(session, "authorize") as authorize:
            with self.assertRaises(RestoreFailure):
                await limited.accept_input(EXECUTION, request)
            with self.assertRaises(RestoreFailure):
                await limited.resume_input(EXECUTION, request, max_passes=1, options=waits.OPTIONS)
            claim.assert_not_called()
            authorize.assert_not_called()
        self.assertEqual(await store.load(EXECUTION), before)
        delivered = await engine.resume_input(EXECUTION, request, max_passes=1, options=waits.OPTIONS)
        self.assertEqual(delivered.receipt.request_id, request.request_id)
        self.assertEqual(await limited.accept_input(EXECUTION, request), delivered.receipt)

    async def test_early_resume_is_rejected_before_start_or_save(self):
        executor, plan = compiled(Group)
        for status in (InvocationStatus.READY, InvocationStatus.RUNNING):
            with self.subTest(status=status):
                owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload())
                graph = owner.graph
                root = graph.records[graph.root]
                owner.begin(root)
                owner.accept(root, await Group().start(Payload()))
                for child in owner.ready():
                    owner.begin(child)
                root.status = status
                root.step_index += 1
                store = MemoryExecutionStore()
                await store.create(EXECUTION, CheckpointCodec.encode(graph))
                before = await store.load(EXECUTION)
                with patch.object(Group, "resume") as resume:
                    with self.assertRaises(RestoreFailure):
                        await executor.run_invocation(plan, EXECUTION, Group.id, REVISION, store,
                                                      owner="retry", workers=1, invocation_limit=4)
                    resume.assert_not_called()
                self.assertEqual(await store.load(EXECUTION), before)
                with self.assertRaises(RestoreFailure):
                    owner.event(root)
                with self.assertRaises(RestoreFailure):
                    owner.ready()

    async def test_capacity_precedes_restored_output_validation(self):
        hooks = AsyncMock()
        executor, plan = compiled(Group, lifecycle=hooks)
        store = MemoryExecutionStore()
        args = plan, EXECUTION, Group.id, REVISION, store
        await executor.run_invocation(*args, owner="first", workers=1, invocation_limit=4)
        before = await store.load(EXECUTION)
        for invalid in json.loads("[4.5, NaN, Infinity, true, 0]"):
            with self.subTest(limit=invalid), self.assertRaises(ValueError):
                await CheckpointCodec.restore(before.blob, plan, invocation_limit=invalid)
        with self.assertRaisesRegex(ValueError, "limit"):
            await executor.run_invocation(*args, owner="small", workers=1, invocation_limit=3)
        hooks.validate_restored.assert_not_called()
        self.assertEqual(await store.load(EXECUTION), before)
        await executor.run_invocation(*args, owner="exact", workers=1, invocation_limit=4)
        hooks.validate_restored.assert_awaited_once()

    async def test_active_capacity_precedes_writes_and_effects(self):
        options = LLMExecutionOptions(player_message="", language="ru", repair_iterations=0, repair_mode=RepairMode.MAXIMUM)
        for store in (PauseAfterCall(), MemoryExecutionStore()):
            with self.subTest(store=type(store)):
                engine = runtime(entry=Group, store=store)
                assert not isinstance(engine, tuple)
                with patch.object(PipelineHooks, "apply_effects", side_effect=Crash), self.assertRaises(Crash):
                    await engine.run(EXECUTION, TaskType.INTENT_DETECTION, max_passes=1, options=options)
                before = await store.load(EXECUTION)
                self.assertEqual(len(InvocationGraph.model_validate_json(before.blob).records), 4)
                with patch.object(PipelineHooks, "apply_effects", new_callable=AsyncMock) as effects:
                    for limit in (3, 4):
                        with patch.object(world, "InvocationOptions", return_value=InvocationOptions(store, 1, limit)):
                            resumed = runtime(entry=Group, store=store)
                        assert not isinstance(resumed, tuple)
                        if limit == 3:
                            with self.assertRaises(RestoreFailure):
                                await resumed.resume(EXECUTION, max_passes=1, options=options)
                            effects.assert_not_called()
                            self.assertEqual(await store.load(EXECUTION), before)
                        else:
                            await resumed.resume(EXECUTION, max_passes=1, options=options)
                            effects.assert_awaited_once()


class CallAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_target_must_match_registration_in_both_directions(self):
        class OtherTarget(CallTarget[Payload, Text, Never]):
            def __eq__(self, other: object) -> bool:
                return True

        _, plan = compiled()
        other = OtherTarget(world.Pipeline.id, world.COUNT.contract_id, world.COUNT.version, Payload, Text, ())
        step = await world.Pipeline().start(Payload())
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, world.Pipeline.id, 4, Payload(), protected=proof)
            root = owner.graph.records[owner.graph.root]
            owner.begin(root)
            before = CheckpointCodec.encode(owner.graph)
            with self.assertRaises(TypeError) as failure:
                owner.accept(root, Call(step.key, other, Payload(), step.state))
            issues, = failure.exception.args
            self.assertEqual([(i.check, i.code, i.request_index) for i in issues],
                             [(StepCheck.TARGET, "undeclared_target", 0)])
            self.assertEqual(CheckpointCodec.encode(owner.graph), before)
            owner.accept(root, replace(step, target=replace(world.COUNT)))
            child, = owner.ready()
            owner.begin(child)
            owner.finish(child, child.identity(), StepEffect(step=Complete(world.Count(value=3))))
            self.assertEqual(owner.ready(), (root,))
            event = owner.event(root)
            with self.assertRaises(TypeError):
                event.get(step.key, other)
            self.assertIsInstance(event.get(step.key, world.COUNT), world.CallSuccess)

    async def test_malformed_group_preserves_indices_and_independent_checks(self):
        _, plan = compiled(Group)
        step = await Group().start(Payload())
        invalid = step.requests[1]
        object.__setattr__(invalid, "input", Text(text="wrong"))
        object.__setattr__(step, "requests", (None, invalid))
        object.__setattr__(step, "state", world.TransformResult(Text(text="wrong")))
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
            root = owner.graph.records[owner.graph.root]
            owner.begin(root)
            before = CheckpointCodec.encode(owner.graph)
            with self.assertRaises(TypeError) as failure:
                owner.accept(root, step)
            issues, = failure.exception.args
            self.assertEqual([(i.check, i.code, i.request_index) for i in issues], [
                (StepCheck.REQUEST, "invalid_request", 0), (StepCheck.STATE, "schema_mismatch", None),
                (StepCheck.INPUT, "schema_mismatch", 1),
            ])
            self.assertEqual(CheckpointCodec.encode(owner.graph), before)

    def test_key_state_and_indexed_inputs_are_reported_before_encoding(self):
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            with self.subTest(protected=proof is not None):
                self._check_invalid_requests(proof)

    def _check_invalid_requests(self, proof: ProtectedValues | None):
        class UncheckedCall(SuspendedCall[BaseModel]):
            def __post_init__(self) -> None:
                pass

        class UncheckedGroup(CallGroup[BaseModel]):
            def __post_init__(self) -> None:
                pass

        _, plan = compiled(Group)
        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
        graph = owner.graph
        root = graph.records[graph.root]
        owner.begin(root)
        before = CheckpointCodec.encode(graph)
        wrong = Text(text="wrong")
        state = wrong if proof is not None else world.TransformResult(wrong)
        invalid = UncheckedCall(CallKey(""), TRANSFORM, wrong, state)
        duplicate = UncheckedCall(CallKey("same"), TRANSFORM, wrong, state)
        cases: tuple[tuple[SuspendedCall[BaseModel] | CallGroup[BaseModel], str, int, int], ...] = (
            (invalid, "string_too_short", 0, 1),
            (UncheckedGroup((invalid, duplicate), state), "string_too_short", 0, 2),
            (UncheckedGroup((duplicate, duplicate), state), "duplicate_key", 1, 2),
        )
        for outcome, code, position, count in cases:
            with self.subTest(code=code, count=count), patch.object(ProtectedValues, "encode") as encode:
                with self.assertRaises(ValueError) as failure:
                    owner.finish(root, root.identity(), StepEffect(step=outcome))
                issues, = failure.exception.args
                self.assertEqual([(i.check, i.code, i.request_index) for i in issues], [
                    (StepCheck.KEY, code, RequestIndex(position)),
                    (StepCheck.STATE, "schema_mismatch", None),
                    *((StepCheck.INPUT, "schema_mismatch", RequestIndex(n)) for n in range(count)),
                ])
                encode.assert_not_called()
                self.assertEqual(CheckpointCodec.encode(graph), before)
                if proof is not None:
                    proof.check_graph(graph)

    async def test_accept_requires_running_attempt_except_exact_replay(self):
        _, plan = compiled(Group)
        step = await Group().start(Payload())
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
            graph = owner.graph
            root = graph.records[graph.root]
            before = CheckpointCodec.encode(graph)
            with self.assertRaises(ValueError):
                owner.accept(root, step)
            self.assertEqual(CheckpointCodec.encode(graph), before)
            owner.begin(root)
            owner.accept(root, step)
            waiting = CheckpointCodec.encode(graph)
            with self.assertRaises(ValueError):
                owner.accept(root, Complete(Text(text="early")))
            owner.accept(root, step)
            self.assertEqual(CheckpointCodec.encode(graph), waiting)
            self.assertEqual(len(owner.ready()), 3)

    def test_detached_slot_cannot_poison_proof_or_read_live_input(self):
        _, plan = compiled(Group)
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            original = Payload()
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, original, True, protected=proof)
            graph = owner.graph
            root = graph.records[graph.root]
            owner.begin(root)
            copy = root.model_copy()
            with self.assertRaises(RestoreFailure):
                owner.encode_slot(copy, InvocationSlot.TERMINAL, Text(text="foreign"), Text)
            copy.execution_id = ExecutionId("foreign")
            with self.assertRaises(RestoreFailure):
                owner.payload(copy, InvocationSlot.INPUT, Payload)
            original_instance = root.plan_instance_id
            root.plan_instance_id = pass_plan_instance(1)
            with self.assertRaises(RestoreFailure):
                owner.payload(root, InvocationSlot.INPUT, Payload)
            with self.assertRaises(RestoreFailure):
                owner.encode_slot(root, InvocationSlot.TERMINAL, Text(text="wrong instance"), Text)
            root.plan_instance_id = original_instance
            self.assertIs(owner.payload(root, InvocationSlot.INPUT, Payload), original)
            output = Text(text="correct")
            owner.finish(root, root.identity(), StepEffect(step=Complete(output)))
            self.assertFalse(owner.ready())
            self.assertIs(owner.payload(root, InvocationSlot.TERMINAL, Text), output)

    def test_root_capacity_failure_allows_retry_with_same_proof(self):
        built = runtime(entry=Group, diamond=True)
        assert isinstance(built, tuple)
        _, plan = built
        proof = ProtectedValues(EXECUTION, FORMAT)
        args = plan, EXECUTION, REVISION, Transform.id
        with self.assertRaisesRegex(ValueError, "limit"):
            InvocationCoordinator.create(*args, 4, None, protected=proof)
        owner = InvocationCoordinator.create(*args, 5, None, protected=proof)
        self.assertEqual(len(owner.graph.records), 5)
        proof.check_graph(owner.graph)
        with self.assertRaises(RestoreFailure):
            InvocationCoordinator.create(*args, 5, None, protected=proof)


class PublicationTests(unittest.IsolatedAsyncioTestCase):
    async def test_join_moves_once_and_failed_dependency_uses_supplied_clock(self):
        built = runtime(entry=Group, diamond=True)
        assert isinstance(built, tuple)
        _, plan = built
        for evidence in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 16, Payload(),
                                                 True, protected=evidence)
            graph = owner.graph
            root = graph.records[graph.root]
            owner.begin(root)
            step = await Group().start(Payload())
            owner.accept(root, step)
            for leaf in owner.ready():
                owner.begin(leaf)
                owner.finish(leaf, leaf.identity(), StepEffect(cancelled=True))
            for _ in range(2):
                self.assertEqual(owner.ready(clock=lambda: 321.5), (root,))
                self.assertEqual((root.step_index, root.step_attempts), (1, 0))
            for request in step.requests:
                child = next(item for item in graph.records.values() if item.call_key == request.key)
                diagnostic, = child.diagnostics
                self.assertEqual((diagnostic.identity, diagnostic.level, diagnostic.timestamp),
                                 (child.identity(), 3, 321.5))
                self.assertIs(owner.payload(child, InvocationSlot.INPUT, TransformRequest), request.input)
            owner.begin(root)
            self.assertEqual((root.step_index, root.step_attempts), (1, 1))
            self.assertIs(owner.payload(root, InvocationSlot.CONTINUATION, Payload), step.state)

    async def test_call_or_group_only_publishes_effect_and_references_once(self):
        _, plan = compiled(Group)
        group = await Group().start(Payload())
        last = group.requests[-1]
        single = Call(last.key, TRANSFORM, TransformRequest(operation="count", value="ok"), Payload())
        for outcome in (single, group):
            requests = outcome.requests if isinstance(outcome, CallGroup) else (outcome,)
            for live in (False, True):
                for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
                    with self.subTest(step=type(outcome), live=live, protected=proof is not None):
                        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, None,
                                                             live, protected=proof)
                        graph = owner.graph
                        root = graph.records[graph.root]
                        owner.begin(root)
                        original = Payload()
                        diagnostic = ExecutionDiagnostic(
                            identity=root.identity(), pass_number=graph.pass_number, phase=ExecutionPhase.PRE_LLM,
                            level=plan.invocation_levels[root.node_id], timestamp=123.0,
                            code=ExecutionEventCode.NODE_STARTED, severity=ExecutionSeverity.INFO,
                            status=NodeStatus.SUCCESS, message="dispatch",
                        )
                        read = DependencyRead(producer=TRANSFORM.node_id, contract_id=TRANSFORM.contract_id,
                                              contract_version=TRANSFORM.version, required=False, result=None)
                        effect = StepEffect(step=outcome, prepared=original, diagnostics=(diagnostic,), reads=(read,),
                                            domain_reads=(DomainReadEvidence(domain="example", revision=None),))
                        before = CheckpointCodec.encode(graph)
                        encode = TransformRequest.model_dump_json

                        def fail_last(value: TransformRequest, *, round_trip: bool) -> str:
                            if value is requests[-1].input:
                                raise ValueError("last request")
                            return encode(value, round_trip=round_trip)

                        with patch.object(TransformRequest, "model_dump_json", fail_last):
                            with self.assertRaisesRegex(ValueError, "last request"):
                                owner.finish(root, root.identity(), effect)
                        self.assertEqual(CheckpointCodec.encode(graph), before)
                        self.assertFalse(owner._live)
                        if proof is not None:
                            proof.check_graph(graph)
                        owner.finish(root, root.identity(), effect)
                        saved = CheckpointCodec.encode(graph)
                        owner.accept(root, outcome)
                        self.assertEqual(CheckpointCodec.encode(graph), saved)
                        self.assertEqual((root.diagnostics, root.reads, root.domain_reads),
                                         (effect.diagnostics, effect.reads, effect.domain_reads))
                        children = owner.ready()
                        self.assertEqual(len(children), len(requests))
                        if live:
                            self.assertIs(owner.payload(root, InvocationSlot.INPUT, Payload), original)
                            self.assertIs(owner.payload(root, InvocationSlot.CONTINUATION, Payload), outcome.state)
                            for child, request in zip(children, requests, strict=True):
                                self.assertIs(owner.payload(child, InvocationSlot.INPUT, TransformRequest), request.input)
