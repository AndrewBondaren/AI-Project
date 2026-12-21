"""CALL admission and recovery through the real scheduler and checkpoint codec."""

import unittest
from unittest.mock import AsyncMock, patch

from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import Claim, RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import (
    CallGroup, Complete, Dispatch, RequestIndex, SuspendedCall,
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
from app.dataModel.engine.dag.identity import CallKey, ExecutionId
from app.dataModel.engine.dag.invocations.record import (
    InvocationGraph, ExecutionCheckpointStatus, InvocationSlot, InvocationStatus,
)
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION, compiled
from tests.dag_typing.invocations.test_world_calls import (
    TRANSFORM, Crash, Group, Payload, PipelineHooks, Text, Transform, runtime,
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
    def test_key_state_and_indexed_inputs_are_reported_before_encoding(self):
        class UncheckedCall(SuspendedCall[Payload]):
            def __post_init__(self) -> None:
                pass

        class UncheckedGroup(CallGroup[Payload]):
            def __post_init__(self) -> None:
                pass

        _, plan = compiled(Group)
        proof = ProtectedValues(EXECUTION, FORMAT)
        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
        graph = owner.graph
        root = graph.records[graph.root]
        owner.begin(root)
        before = CheckpointCodec.encode(graph)
        wrong = Text(text="wrong")
        invalid = UncheckedCall(CallKey(""), TRANSFORM, wrong, wrong)
        duplicate = UncheckedCall(CallKey("same"), TRANSFORM, wrong, wrong)
        cases: tuple[tuple[SuspendedCall[Payload] | CallGroup[Payload], str, int, int], ...] = (
            (invalid, "string_too_short", 0, 1),
            (UncheckedGroup((invalid, duplicate), wrong), "string_too_short", 0, 2),
            (UncheckedGroup((duplicate, duplicate), wrong), "duplicate_key", 1, 2),
        )
        for outcome, code, position, count in cases:
            with self.subTest(code=code, count=count), patch.object(proof, "encode") as encode:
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
