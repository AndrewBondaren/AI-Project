"""Root-level dispatch, cancellation and reuse through the workflow entry point."""

import asyncio
import unittest
from dataclasses import replace
from unittest.mock import patch

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.dag.executionLevelSnapshot import python_level_decision
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.execution.nodeOutcome import GateSignal, LevelDecision
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.executionPhase import ExecutionPhase
from app.dataModel.engine.dag.identity import DomainRevision, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationStatus
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from tests.dag_typing.invocations.calls.test_pass import workflow
from tests.dag_typing.invocations.test_protected_values import EXECUTION, REVISION
from tests.dag_typing.invocations.test_world_calls import GraphRuleState, Left, Merge, Payload, Right, Source


class WorkflowBarrierTests(unittest.IsolatedAsyncioTestCase):
    async def test_stopped_level_never_dispatches_a_consumer_of_the_successful_sibling(self):
        for workers in (1, 2):
            for failed, good in ((Left.id, Right.id), (Right.id, Left.id)):
                for decision in (LevelDecision.FAIL, LevelDecision.CANCEL, LevelDecision.REPLAN):
                    store = MemoryExecutionStore()
                    registry, compiler, executor = workflow(
                        store, Left(), Right(), Source(deps=(good,)), Merge(deps=(failed, Source.id)), workers=workers,
                    )
                    plan = compiler.compile(GraphRuleState(), invocation_root=Merge.id)
                    calls = []
                    run = executor._invocation_step

                    async def step(owner, record):
                        calls.append(record.node_id)
                        if record.node_id != failed:
                            return await run(owner, record)
                        gate = GateSignal(TaskType.SCENE_INIT, "replan") if decision == LevelDecision.REPLAN else None
                        return StepEffect(cancelled=decision == LevelDecision.CANCEL, gate=gate)

                    with self.subTest(workers=workers, failed=failed, decision=decision), patch.object(
                        executor, "_invocation_step", step,
                    ):
                        for _ in range(2):
                            state = ExecutionState(EXECUTION, registry)
                            result = await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION)
                            self.assertEqual(result, decision)
                            self.assertCountEqual(calls, (failed, good))
                            self.assertEqual([i.node_id for i in state.catalog.current_outputs], [good])
                            graph = CheckpointCodec.decode((await store.load(EXECUTION)).blob, plan)
                            skipped = graph.records[state.catalog.instance.bindings[Source.id]]
                            self.assertEqual((skipped.status, skipped.attempt_counter), (InvocationStatus.READY, 0))

    async def test_repeated_parent_cancel_waits_for_cleanup_and_publishes_sibling(self):
        started, cleaning, release, done = (asyncio.Event() for _ in range(4))

        class Slow(Right):
            async def execute(self, input: Payload) -> Payload:
                started.set()
                try:
                    await asyncio.Future()
                finally:
                    cleaning.set()
                    await release.wait()
                    done.set()
                return input

        store = MemoryExecutionStore()
        registry, compiler, executor = workflow(store, Left(), Slow(), Source(deps=(Left.id, Slow.id)))
        plan = compiler.compile(GraphRuleState(), invocation_root=Source.id)
        state = ExecutionState(EXECUTION, registry)
        task = asyncio.create_task(executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION))
        try:
            await asyncio.wait_for(started.wait(), 5)
            task.cancel()
            await asyncio.wait_for(cleaning.wait(), 5)
            task.cancel()
            await asyncio.sleep(0)
            self.assertFalse(task.done())
        finally:
            release.set()
        self.assertEqual(await asyncio.wait_for(task, 5), LevelDecision.CANCEL)
        self.assertTrue(done.is_set())
        self.assertIsNotNone(state.levels[-1].cancel_requested_at)
        self.assertEqual({t.identity.node_id: t.status for t in state.traces},
                         {Left.id: NodeStatus.SUCCESS, Right.id: NodeStatus.CANCELLED})
        graph = CheckpointCodec.decode((await store.load(EXECUTION)).blob, plan)
        self.assertEqual(graph.records[state.catalog.instance.bindings[Right.id]].status, InvocationStatus.CANCELLED)
        self.assertEqual([i.node_id for i in state.catalog.current_outputs], [Left.id])
        reopened = ExecutionState(EXECUTION, registry)
        self.assertEqual(await executor.run_python_phase(plan, reopened, ExecutionPhase.PRE_LLM, REVISION),
                         LevelDecision.CANCEL)
        self.assertEqual([t.identity for t in reopened.traces], [t.identity for t in state.traces])

    async def test_rerun_invalidates_actual_consumer_and_reuses_independent_sibling(self):
        store = MemoryExecutionStore()
        registry, compiler, executor = workflow(store, Left(), Right(), Merge(deps=(Left.id, Right.id)),
                                                read_dependencies=(Merge.id,))
        plan = compiler.compile(GraphRuleState(), invocation_root=Merge.id)
        state = ExecutionState(EXECUTION, registry)
        for rerun in ((), (Left.id,), ()):
            result = await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION, rerun=rerun)
            self.assertEqual(result, LevelDecision.CONTINUE)
        graph = CheckpointCodec.decode((await store.load(EXECUTION)).blob, plan)
        records = {r.node_id: r for r in graph.records.values()}
        self.assertEqual({node: r.attempt_counter for node, r in records.items()},
                         {Left.id: 2, Right.id: 1, Merge.id: 2})
        self.assertEqual([r.result for r in records[Merge.id].reads],
                         [records[Left.id].identity(), records[Right.id].identity()])
        self.assertEqual(len(state.traces), 5)
        self.assertEqual(state.levels[-1].reused_outputs, (records[Merge.id].identity(),))

    async def test_failed_prerequisite_can_recover_after_rerun_and_restart(self):
        for restart in (False, True):
            seen = []

            class Producer(Left):
                async def prepare_input(self, view):
                    seen.append({item.node_id for item in state.catalog.current_outputs})
                    return Payload()

                async def execute(self, input: Payload) -> Payload:
                    if len(seen) == 2:
                        raise RuntimeError("transient failure")
                    return input

            store = MemoryExecutionStore()
            registry, compiler, executor = workflow(store, Producer(), Right(), Merge(deps=(Left.id, Right.id)),
                                                    read_dependencies=(Merge.id,))
            plan = compiler.compile(GraphRuleState(), invocation_root=Merge.id)
            state = ExecutionState(EXECUTION, registry)
            for index, expected in enumerate((LevelDecision.CONTINUE, LevelDecision.FAIL, LevelDecision.CONTINUE)):
                if index == 2 and restart:
                    state = ExecutionState(EXECUTION, registry)
                decision = await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION,
                                                           rerun=(Left.id,) if index else ())
                self.assertEqual(decision, expected)
            self.assertEqual(seen[1], {Right.id})
            graph = CheckpointCodec.decode((await store.load(EXECUTION)).blob, plan)
            records = {r.node_id: r for r in graph.records.values()}
            self.assertEqual({n: r.attempt_counter for n, r in records.items()}, {Left.id: 3, Right.id: 1, Merge.id: 3})
            self.assertEqual([r.result for r in records[Merge.id].reads],
                             [records[Left.id].identity(), records[Right.id].identity()])

    async def test_repeat_failure_and_mismatched_catalog_remain_quiescent(self):
        calls = []

        class Flaky(Source):
            async def execute(self, input: Payload) -> Payload:
                calls.append(self.id)
                if len(calls) == 1:
                    raise RuntimeError("first")
                return input

        registry, compiler, executor = workflow(MemoryExecutionStore(), Flaky())
        plan = compiler.compile(GraphRuleState(), invocation_root=Source.id)
        state = ExecutionState(EXECUTION, registry)
        for current in (state, state, ExecutionState(EXECUTION, registry)):
            self.assertEqual(await executor.run_python_phase(plan, current, ExecutionPhase.PRE_LLM, REVISION),
                             LevelDecision.FAIL)
            self.assertEqual(current.catalog.capture().attempt_counters, ((Source.id, 1),))
            self.assertEqual(len(current.traces), 1)
            self.assertEqual(current.levels[-1].failure, state.levels[0].failure)
        other = ExecutionState(EXECUTION, registry)
        other.catalog.close_attempt(other.catalog.begin_attempt(Source.id, PlanRevision("foreign")))
        before = other.catalog.capture()
        with self.assertRaises(RestoreFailure):
            await executor.run_python_phase(plan, other, ExecutionPhase.PRE_LLM, REVISION)
        self.assertEqual(other.catalog.capture(), before)
        self.assertEqual(await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION,
                                                         rerun=(Source.id,)), LevelDecision.CONTINUE)
        self.assertEqual(len(calls), 2)
        self.assertEqual(state.catalog.current_outputs[0].attempt, 2)

    async def test_domain_revision_controls_reuse_for_both_routes(self):
        revision = DomainRevision("v1")
        for root in (None, Merge.id):
            for recorded, confirmed, reuse in (
                (None, {"probe": revision}, False), (revision, None, False),
                (revision, {"probe": DomainRevision("other")}, False), (revision, {"probe": revision}, True),
            ):
                class Reading(Left):
                    async def prepare_input(self, view):
                        view.record_domain_read("probe", recorded)
                        return Payload()

                registry, compiler, executor = workflow(MemoryExecutionStore(), Reading(), Right(),
                                                        Merge(deps=(Left.id, Right.id)), read_dependencies=(Merge.id,))
                plan = compiler.compile(GraphRuleState(), invocation_root=root)
                state = ExecutionState(EXECUTION, registry)
                for _ in range(2):
                    result = await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION,
                                                             confirmed_domain_revisions=confirmed)
                    self.assertEqual(result, LevelDecision.CONTINUE)
                attempt = 1 if reuse else 2
                self.assertEqual(dict(state.catalog.attempt_counters), {Left.id: attempt, Right.id: 1, Merge.id: attempt})
                if root is not None:
                    fresh = ExecutionState(EXECUTION, registry)
                    await executor.run_python_phase(plan, fresh, ExecutionPhase.PRE_LLM, REVISION,
                                                    confirmed_domain_revisions=confirmed)
                    self.assertEqual(dict(fresh.catalog.attempt_counters)[Left.id], attempt if reuse else attempt + 1)

    async def test_gate_conflict_and_decision_agree(self):
        registry, compiler, executor = workflow(MemoryExecutionStore(), Source())
        plan = compiler.compile(GraphRuleState(), invocation_root=Source.id)
        state = ExecutionState(EXECUTION, registry)
        await executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION)
        level = state.levels[-1]
        gate = replace(level.traces[0], status=NodeStatus.GATED, gate=GateSignal(TaskType.SCENE_INIT))
        for count, decision in enumerate((LevelDecision.CONTINUE, LevelDecision.REPLAN, LevelDecision.FAIL)):
            traces = (gate,) * count
            self.assertEqual(replace(level, traces=traces).gate_conflict, count == 2)
            self.assertEqual(python_level_decision(traces, None), decision)
            failed = traces + (replace(level.traces[0], status=NodeStatus.FAILED),)
            self.assertEqual(python_level_decision(failed, None), LevelDecision.FAIL)
            self.assertEqual(python_level_decision(failed, level.completed_at), LevelDecision.CANCEL)
