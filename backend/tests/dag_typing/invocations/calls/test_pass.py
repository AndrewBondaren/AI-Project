"""Pass transitions, reuse and level decisions in the invocation workflow."""

import asyncio
import unittest
from unittest.mock import patch

from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.inputWait import Failed
from app.application.engine.contracts.invocation.nodeStep import Complete
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.dag.workflow.scheduler import has_pending_work
from app.application.engine.runtime.execution.nodeOutcome import LevelDecision
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.executionPhase import ExecutionPhase
from app.dataModel.engine.dag.identity import ContractId, ContractVersion, PlanRevision, pass_plan_instance, root_plan_instance
from app.dataModel.engine.dag.invocations.record import InvocationStatus
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.test_input_wait import OPTIONS, Session
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION
from tests.dag_typing.invocations.test_world_calls import Group, Left, Payload, Right, Source, Text, Transform, TransformRequest
from tests.dag_typing.llm import test_group as groups


class PassTests(unittest.IsolatedAsyncioTestCase):
    async def test_prerequisite_failure_gets_one_new_identity_across_ready_and_restore(self):
        _, compiler, executor = workflow(MemoryExecutionStore(), Source(), Left(deps=(Source.id,)))
        plan = compiler.compile(world.GraphRuleState(), invocation_root=Left.id)
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Left.id, 2, None, protected=proof)
            graph = owner.graph
            root = graph.records[graph.root]
            while batch := owner.ready():
                for item in batch:
                    owner.begin(item)
                    owner.finish(item, item.identity(), await executor._invocation_step(owner, item))
            previous = root.identity()
            history = root.diagnostics
            revision = PlanRevision("2")
            owner.next_pass(Left.id, revision, set(), root_plan_instance())
            producer, = owner.ready()
            owner.begin(producer)
            owner.finish(producer, producer.identity(), StepEffect(cancelled=True))
            self.assertFalse(owner.ready())
            before = CheckpointCodec.encode(graph)
            self.assertFalse(owner.ready())
            self.assertEqual(CheckpointCodec.encode(graph), before)
            reopened = CheckpointCodec.decode(before, plan, protected=proof).records[graph.root]
            self.assertEqual(reopened.diagnostics[:-1], history)
            self.assertEqual(reopened.identity(), reopened.diagnostics[-1].identity)
            self.assertEqual(reopened.identity(), root.identity())
            self.assertNotEqual(reopened.identity().result_key, previous.result_key)
            self.assertEqual((reopened.attempt_counter, reopened.plan_revision), (previous.attempt + 1, revision))
            self.assertEqual(reopened.step_attempts, 0)

    def test_capacity_refusal_preserves_pass_and_proof_for_exact_retry(self):
        runtime = world.runtime(entry=Group, diamond=True)
        assert isinstance(runtime, tuple)
        _, plan = runtime
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 5, Payload(),
                                                 identity_required=True, protected=proof)
            graph = owner.graph
            root = graph.records[graph.root]
            owner.begin(root)
            value = Text(text="finished")
            owner.accept(root, Complete(value))
            before = CheckpointCodec.encode(graph)
            revision, instance = PlanRevision("2"), pass_plan_instance(1)
            with self.assertRaisesRegex(ValueError, "limit"):
                owner.next_pass(Transform.id, revision, set(), instance)
            self.assertEqual(CheckpointCodec.encode(graph), before)
            self.assertIs(owner.payload(root, world.InvocationSlot.TERMINAL, Text), value)
            if proof is not None:
                proof.check_graph(graph)
            owner.limit = 6
            owner.next_pass(Transform.id, revision, set(), instance)
            self.assertEqual((graph.pass_number, graph.revision, len(graph.records)), (1, revision, 6))
            self.assertEqual(graph.records[graph.root].plan_instance_id, instance)
            self.assertIs(graph.records[root.invocation_id], root)
            if proof is not None:
                proof.check_graph(graph)

    async def test_invalidation_follows_reads_but_scheduling_keeps_order_only_edges(self):
        runtime = world.runtime(entry=Group, diamond=True)
        assert isinstance(runtime, tuple)
        executor, plan = runtime
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Transform.id, 5,
                                                 TransformRequest(operation="count", value="ok"), protected=proof)
            while batch := owner.ready():
                for record in batch:
                    owner.begin(record)
                    owner.finish(record, record.identity(), await executor._invocation_step(owner, record))
            graph = owner.graph
            previous = {record.node_id: record.identity() for record in graph.records.values()}
            self.assertTrue(all(r.status == InvocationStatus.SUCCEEDED for r in graph.records.values()))
            reusable = {identity.invocation_id for node, identity in previous.items() if node != Left.id}
            owner.next_pass(Transform.id, PlanRevision("2"), reusable, root_plan_instance())
            for record in graph.records.values():
                if record.node_id in (Source.id, Right.id, Transform.id):
                    self.assertEqual(record.status, InvocationStatus.SUCCEEDED)
                    self.assertEqual(record.identity(), previous[record.node_id])
                else:
                    self.assertEqual(record.status, InvocationStatus.READY)
                    self.assertIsNone(record.terminal)
            self.assertEqual([r.node_id for r in owner.ready()], [Left.id])
            restored = CheckpointCodec.decode(CheckpointCodec.encode(graph), plan, protected=proof)
            self.assertTrue(has_pending_work(restored))
            for node in (Left.id, world.Merge.id):
                record, = owner.ready()
                self.assertEqual(record.node_id, node)
                owner.begin(record)
                owner.finish(record, record.identity(), await executor._invocation_step(owner, record))
            self.assertFalse(has_pending_work(graph))
            self.assertEqual(graph.records[graph.root].identity(), previous[Transform.id])


def workflow(store: MemoryExecutionStore, *nodes: Source, workers: int = 2, session: Session | None = None,
             read_dependencies: tuple[world.NodeId, ...] = ()):
    registry, bindings = world.NodeRegistry(), world.GraphBindings()
    for node in nodes:
        reads = tuple(world.RequiredOutput(world.OutputRef(dep, Payload)) for dep in node.deps
                      if node.id in read_dependencies)
        registry.register_python(type(node), world.FakeExecutor, world.NodeContract(
            Payload, Payload, ContractId(node.id), ContractVersion("1"), reads, error_types=(),
        ))
        bindings.nodes[node.id] = node
    compiler = world.GraphCompiler(registry, bindings, compile_rules=lambda _: (), evaluate_rules=lambda *_: True)
    compiler.precompile()
    executor = world.DAGExecutor(world.NodeRunner(world.ContractValidator(), world.NodeValidator()),
                                 {world.FakeExecutor: world.FakeExecutor()},
                                 invocation_options=InvocationOptions(store, workers, len(nodes), interaction=session),
                                 emit=lambda _: None)
    return registry, compiler, executor


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_reused_root_waits_for_order_only_dependency_without_repeating(self):
        await self._second_pass(reuse=True, fail=False)

    async def test_current_failure_survives_reopen_with_and_without_root_reuse(self):
        for reuse in (True, False):
            with self.subTest(reuse=reuse):
                await self._second_pass(reuse=reuse, fail=True)

    async def _second_pass(self, *, reuse: bool, fail: bool) -> None:
        calls: list[str] = []

        class Producer(Source):
            async def execute(self, input: Payload) -> Payload:
                calls.append(self.id)
                if fail and calls.count(self.id) == 2:
                    raise RuntimeError("second pass")
                return input

        class Consumer(Left):
            async def execute(self, input: Payload) -> Payload:
                calls.append(self.id)
                return input

        store = MemoryExecutionStore()
        registry, compiler, executor = workflow(store, Producer(skip_on_replan=False),
                                                Consumer(deps=(Producer.id,), skip_on_replan=reuse),
                                                session=Session("a") if fail else None)
        plan = compiler.compile(world.GraphRuleState(), invocation_root=Left.id)

        class Hooks(world.PipelineHooks):
            response_type = Payload
            reads = (world.RequiredOutput(world.OutputRef(Left.id, Payload)),)
            transitions = 0

            def transition(self, view):
                self.transitions += 1
                return TaskType.INTENT_DETECTION if self.transitions == 1 else None

            def compile(self, task_type, pass_number):
                return PlanRevision(str(pass_number + 1)), self.plan

        group = groups.GroupTests()
        group.setUp()
        request = groups.Request([])
        engine = world.DAGEngine(executor, group.aggregate, registry, Hooks(plan), request,
                                 world.ExecutionSnapshotService(), world.SnapshotStore(), emit=lambda _: None)
        result = await engine.run(EXECUTION, TaskType.INTENT_DETECTION, max_passes=2, options=OPTIONS)
        self.assertFalse(request.calls)
        graph = CheckpointCodec.decode((await store.load(EXECUTION)).blob, plan)
        self.assertEqual(graph.pass_number, 1)
        self.assertEqual(len(graph.records), 2)
        if fail:
            self.assertEqual(result, Failed("execute: RuntimeError"))
            self.assertEqual(graph.failure, "execute: RuntimeError")
            self.assertEqual(await engine.resume(EXECUTION, max_passes=2, options=OPTIONS), result)
            self.assertEqual(calls, [Source.id, Left.id, Source.id])
            root = graph.records[graph.root]
            first = root.diagnostics[0]
            self.assertEqual((first.status, first.identity.attempt, first.identity.plan_revision),
                             (NodeStatus.SUCCESS, 1, REVISION))
            if reuse:
                self.assertEqual(root.identity(), first.identity)
                self.assertEqual(root.diagnostics, (first,))
                self.assertEqual(Payload.model_validate_json(root.terminal_payload()), Payload())
            else:
                self.assertEqual(root.status, InvocationStatus.FAILED)
                self.assertNotEqual(root.identity().result_key, first.identity.result_key)
                self.assertEqual((root.attempt_counter, root.plan_revision), (2, PlanRevision("2")))
                self.assertEqual(root.diagnostics[-1].identity, root.identity())
            return
        self.assertEqual(result, world.ResolveResult(True, Payload()))
        for record in graph.records.values():
            expected = 2 if record.node_id == Source.id else 1
            self.assertEqual((record.status, record.attempt_counter), (InvocationStatus.SUCCEEDED, expected))

    async def test_cancel_precedes_failure_regardless_of_sibling_order(self):
        for cancelled in (Left.id, Right.id):
            class First(Left):
                async def execute(self, input: Payload) -> Payload:
                    if self.id == cancelled:
                        raise asyncio.CancelledError()
                    raise RuntimeError("failure")

            class Second(Right):
                async def execute(self, input: Payload) -> Payload:
                    if self.id == cancelled:
                        raise asyncio.CancelledError()
                    raise RuntimeError("failure")

            for workers in (1, 2):
                registry, compiler, executor = workflow(MemoryExecutionStore(), First(), Second(),
                                                        Source(deps=(First.id, Second.id)), workers=workers)
                for root in (None, Source.id):
                    plan = compiler.compile(world.GraphRuleState(), invocation_root=root)
                    state = ExecutionState(EXECUTION, registry)
                    decision = await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION)
                    self.assertEqual(decision, LevelDecision.CANCEL)
                    self.assertEqual(len(state.traces), 2)
                    self.assertEqual({t.identity.node_id: t.status for t in state.traces},
                                     {n: NodeStatus.CANCELLED if n == cancelled else NodeStatus.FAILED
                                      for n in (Left.id, Right.id)})

    async def test_restart_after_failure_runs_only_unfinished_sibling(self):
        calls: list[str] = []

        class First(Left):
            async def execute(self, input: Payload) -> Payload:
                calls.append(self.id)
                raise RuntimeError("first")

        class Second(Right):
            async def execute(self, input: Payload) -> Payload:
                calls.append(self.id)
                return input

        store = MemoryExecutionStore()
        registry, compiler, executor = workflow(store, First(), Second(), Source(deps=(First.id, Second.id)), workers=1)
        plan = compiler.compile(world.GraphRuleState(), invocation_root=Source.id)
        save = store.checkpoint

        async def interrupt(*args):
            revision = await save(*args)
            if calls == [Left.id]:
                raise world.Crash()
            return revision

        with patch.object(store, "checkpoint", interrupt), patch.object(Source, "execute") as root:
            with self.assertRaises(world.Crash):
                await executor.run_python_phase(plan, ExecutionState(EXECUTION, registry), ExecutionPhase.PRE_LLM, REVISION)
            root.assert_not_called()
        paused = CheckpointCodec.decode((await store.load(EXECUTION)).blob, plan)
        sibling = next(item for item in paused.records.values() if item.node_id == Right.id)
        self.assertEqual((sibling.status, sibling.attempt_counter), (InvocationStatus.READY, 0))
        state = ExecutionState(EXECUTION, registry)
        with patch.object(Source, "execute") as root:
            decision = await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION)
            root.assert_not_called()
        self.assertEqual(decision, LevelDecision.FAIL)
        self.assertEqual(calls, [Left.id, Right.id])
        self.assertEqual([(t.identity.attempt, t.status) for t in state.traces],
                         [(1, NodeStatus.FAILED), (1, NodeStatus.SUCCESS)])
