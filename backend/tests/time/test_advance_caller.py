"""Explicit-input DAG evidence; fixtures are not a production capture producer."""
import unittest
import asyncio
from unittest.mock import patch
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection
from app.dataModel.time.reads.capture import TimeCapture

from tests.dag_typing.invocations.test_world_calls import (
    NodeRegistry, GraphBindings, GraphCompiler, GraphRuleState, DAGExecutor,
    NodeRunner, ContractValidator, NodeValidator, ExecutionId, PlanRevision,
)
from app.application.engine.nodes.time import registration as registrations
from app.application.engine.nodes.time.prepareTimeAdvanceNode import PrepareTimeAdvanceNode
from app.application.engine.nodes.time.prepareTimeSectionNode import PrepareTimeSectionNode
from app.application.engine.nodes.time.prepareTimeChangesNode import PrepareTimeChangesNode
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.time.composition.factory import make_time_advance_pipeline
from app.dataModel.engine.dag.invocations.record import InvocationGraph
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeChangesOutput, TimeAdvanceCallerState, TimeAdvanceCallerPhase
from app.dataModel.time.changes.advance import PrepareAdvance
from app.dataModel.time.changes.section import TimeAdvanceSection
from app.dataModel.time.results.errors import TimeAdvanceMustBePositive, TimeRangeOverflow
from app.dataModel.time.values.duration import TimeDuration
from app.dataModel.time.values.point import MAX_SECONDS
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.application.engine.nodes.time.prepareTimeChangesNode import ADVANCE_KEY, ADVANCE_TARGET, SECTION_KEY, SECTION_TARGET
from app.application.engine.contracts.invocation.nodeStep import Call, Complete
from app.application.engine.contracts.invocation.resumeEvent import CallResults, ReturnedCall, CallSuccess, CallCancelled, CallRuntimeFailure
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeAdvanceOutput
from app.dataModel.engine.nodes.time.contracts import PrepareTimeSectionOutput
from app.dataModel.time.results.section import TimeSectionContextMismatch
from app.dataModel.engine.dag.identity import ExecutionIdentity, InvocationId, NodeId


class Paused(Exception):
    pass


class PauseStore(MemoryExecutionStore):
    def __init__(self, phase):
        super().__init__()
        self.phase = phase

    async def checkpoint(self, claim, revision, status, blob):
        saved = await super().checkpoint(claim, revision, status, blob)
        graph = InvocationGraph.model_validate_json(blob)
        root = graph.records[graph.root]
        if root.status == "WAITING_CALLS" and root.continuation is not None:
            if TimeAdvanceCallerState.model_validate_json(root.continuation).phase == self.phase:
                raise Paused()
        return saved


def request(seconds=0, duration=1):
    publication = WorldPublicationRef(world_uid="w1", publication_id="explicit-Q", pack_hash="d" * 64,
        snapshot_head=None, active_timeline_id="t1", gameplay_started=True)
    # Construct the capture separately so MAX_SECONDS does not prepare an overflowing fixture patch.
    from app.dataModel.time.reads.capture import TimeCapture
    from app.dataModel.time.values.point import TimePoint
    return PrepareAdvance(operation_id="op", base=TimeCapture(publication=publication,
        point=TimePoint(world_uid="w1", timeline_id="t1", seconds=seconds, nanoseconds=0)),
        duration=TimeDuration(seconds=duration, nanoseconds=0))


def runtime():
    registry, bindings = NodeRegistry(), GraphBindings()
    pipeline = make_time_advance_pipeline()
    for cls, contract in ((PrepareTimeAdvanceNode, registrations.PREPARE_TIME_ADVANCE_CONTRACT),
                          (PrepareTimeSectionNode, registrations.PREPARE_TIME_SECTION_CONTRACT)):
        registry.register_python(cls, PythonNodeExecutor, contract)
        bindings.nodes[cls.id] = cls(pipeline=pipeline)
    registry.register_resumable(PrepareTimeChangesNode, PythonNodeExecutor, registrations.PREPARE_TIME_CHANGES_CONTRACT)
    bindings.nodes[PrepareTimeChangesNode.id] = PrepareTimeChangesNode()
    compiler = GraphCompiler(registry, bindings, compile_rules=lambda _: (), evaluate_rules=lambda *_: True)
    compiler.precompile()
    plan = compiler.compile(GraphRuleState(), invocation_root=PrepareTimeChangesNode.id)
    return DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()),
        {PythonNodeExecutor: PythonNodeExecutor()}), plan


class AdvanceCallerTests(unittest.IsolatedAsyncioTestCase):
    async def test_resume_guards_and_original_operands(self):
        parent, value = PrepareTimeChangesNode(), request()
        state = TimeAdvanceCallerState(request=value, phase=TimeAdvanceCallerPhase.ADVANCE)
        pipeline = make_time_advance_pipeline()
        for other_operation, other_publication in (("foreign", value.base.publication),
                (value.operation_id, WorldPublicationRef(world_uid="w1", publication_id="other-Q", pack_hash="d" * 64,
                    snapshot_head=None, active_timeline_id="t1", gameplay_started=True))):
            from app.dataModel.time.reads.capture import TimeCapture
            foreign = PrepareAdvance(operation_id=other_operation,
                base=TimeCapture(publication=other_publication, point=value.base.point), duration=value.duration)
            result = await parent.resume(state, CallResults((ReturnedCall(ADVANCE_KEY, ADVANCE_TARGET,
                CallSuccess(PrepareTimeAdvanceOutput(value=pipeline.prepare_advance(foreign)))),)))
            self.assertIsInstance(result, Call)
            assert isinstance(result, Call)
            from app.dataModel.engine.nodes.time.contracts import PrepareTimeSectionInput
            self.assertIsInstance(result.input, PrepareTimeSectionInput)
            assert isinstance(result.input, PrepareTimeSectionInput)
            self.assertEqual(result.input.request.operation_id, value.operation_id)
            self.assertEqual(result.input.request.expected_world, value.base.publication)
            section = pipeline.prepare_section(result.input.request)
            self.assertIsInstance(section, TimeSectionContextMismatch)
            terminal = await parent.resume(result.state, CallResults((ReturnedCall(SECTION_KEY, SECTION_TARGET,
                CallSuccess(PrepareTimeSectionOutput(value=section))),)))
            self.assertIsInstance(terminal, Complete)
        output = PrepareTimeAdvanceOutput(value=pipeline.prepare_advance(value))
        for event, error in ((CallResults(()), KeyError),
            (CallResults((ReturnedCall(ADVANCE_KEY, SECTION_TARGET, CallSuccess(output)),)), TypeError),
            (CallResults((ReturnedCall(ADVANCE_KEY, ADVANCE_TARGET, CallSuccess(value)),)), TypeError)):
            with self.assertRaises(error):
                await parent.resume(state, event)
        with self.assertRaises(asyncio.CancelledError):
            await parent.resume(state, CallResults((ReturnedCall(ADVANCE_KEY, ADVANCE_TARGET, CallCancelled()),)))
        identity = ExecutionIdentity(execution_id=ExecutionId("x"), invocation_id=InvocationId("i"),
            node_id=NodeId("prepare_time_advance"), attempt=1, plan_revision=PlanRevision("1"))
        with self.assertRaises(RuntimeError):
            await parent.resume(state, CallResults((ReturnedCall(ADVANCE_KEY, ADVANCE_TARGET, CallRuntimeFailure(identity)),)))

    async def test_real_calls_and_owning_refusals(self):
        for value, expected, count in ((request(), TimeAdvanceSection, 3),
                                      (request(duration=0), TimeAdvanceMustBePositive, 2),
                                      (request(seconds=MAX_SECONDS), TimeRangeOverflow, 2)):
            with self.subTest(expected=expected):
                executor, plan = runtime()
                store, key = MemoryExecutionStore(), ExecutionId("explicit-time")
                await executor.run_invocation(plan, key, PrepareTimeChangesNode.id, PlanRevision("1"), store,
                    owner="test", workers=1, invocation_limit=10, input=value)
                graph = await CheckpointCodec.restore((await store.load(key)).blob, plan)
                self.assertEqual(len(graph.records), count)
                root = graph.records[graph.root]
                self.assertEqual(root.status, "SUCCEEDED")
                result = PrepareTimeChangesOutput.model_validate_json(root.terminal_payload()).value
                self.assertIs(type(result), expected)
                if isinstance(result, TimeAdvanceSection):
                    self.assertEqual(result.patches[0].proposal.base, value.base)
                    self.assertEqual(result.patches[0].proposal.operation_id, value.operation_id)

    async def test_restore_both_call_phases(self):
        for phase in TimeAdvanceCallerPhase:
            with self.subTest(phase=phase):
                executor, plan = runtime()
                store, key = PauseStore(phase), ExecutionId("checkpoint-time")
                value = request()
                with self.assertRaises(Paused):
                    await executor.run_invocation(plan, key, PrepareTimeChangesNode.id, PlanRevision("1"), store,
                        owner="before", workers=1, invocation_limit=10, input=value)
                saved = await store.load(key)
                graph = await CheckpointCodec.restore(saved.blob, plan)
                state = TimeAdvanceCallerState.model_validate_json(graph.records[graph.root].continuation)
                self.assertEqual(state.request, value)
                self.assertIs(state.phase, phase)
                fresh = MemoryExecutionStore()
                await fresh.create(key, saved.blob)
                executor, plan = runtime()
                await executor.run_invocation(plan, key, PrepareTimeChangesNode.id, PlanRevision("1"), fresh,
                    owner="after", workers=1, invocation_limit=10)
                final = await CheckpointCodec.restore((await fresh.load(key)).blob, plan)
                self.assertEqual(len(final.records), 3)
                self.assertEqual(final.records[final.root].status, "SUCCEEDED")

    async def test_refusals_continue_after_paused_checkpoint(self):
        pipeline = make_time_advance_pipeline()
        for mode in ("zero", "overflow", "operation", "publication"):
            with self.subTest(mode=mode):
                value = request(duration=0) if mode == "zero" else request(seconds=MAX_SECONDS) if mode == "overflow" else request()
                phase = TimeAdvanceCallerPhase.ADVANCE if mode in ("zero", "overflow") else TimeAdvanceCallerPhase.SECTION
                foreign_q = WorldPublicationRef(world_uid="w1", publication_id="foreign-Q", pack_hash="d" * 64,
                    snapshot_head=None, active_timeline_id="t1", gameplay_started=True)
                supplied = PrepareAdvance(operation_id="foreign-op" if mode == "operation" else value.operation_id,
                    base=TimeCapture(publication=foreign_q if mode == "publication" else value.base.publication,
                                     point=value.base.point), duration=value.duration)
                candidate = pipeline.prepare_advance(supplied)
                from app.dataModel.time.changes.advance import TimeAdvanceProposal
                expected = pipeline.prepare_section(PrepareTimeAdvanceSection(proposal=candidate,
                    operation_id=value.operation_id, expected_world=value.base.publication)) if isinstance(candidate, TimeAdvanceProposal) else candidate
                before_calls = []

                async def supplied_advance(node: PrepareTimeAdvanceNode, incoming: PrepareAdvance) -> PrepareTimeAdvanceOutput:
                    before_calls.append(incoming)
                    return PrepareTimeAdvanceOutput(value=node.pipeline.prepare_advance(supplied))

                executor, plan = runtime()
                store, key = PauseStore(phase), ExecutionId("paused-refusal")
                # SECTION cases inject a foreign proposal before the pause; the refusal itself
                # is produced by the real section owner only after checkpoint restoration.
                with patch.object(PrepareTimeAdvanceNode, "execute", supplied_advance):
                    with self.assertRaises(Paused):
                        await executor.run_invocation(plan, key, PrepareTimeChangesNode.id, PlanRevision("1"), store,
                            owner="before", workers=1, invocation_limit=10, input=value)
                self.assertEqual(len(before_calls), 0 if phase is TimeAdvanceCallerPhase.ADVANCE else 1)
                saved = await store.load(key)
                graph = await CheckpointCodec.restore(saved.blob, plan)
                root = graph.records[graph.root]
                self.assertEqual(root.status, "WAITING_CALLS")
                self.assertIsNone(root.terminal)
                self.assertIs(TimeAdvanceCallerState.model_validate_json(root.continuation).phase, phase)
                fresh = MemoryExecutionStore()
                await fresh.create(key, saved.blob)
                calls = []
                advance_execute, section_execute = PrepareTimeAdvanceNode.execute, PrepareTimeSectionNode.execute

                async def advance(node, incoming):
                    calls.append("advance")
                    return await advance_execute(node, incoming)

                async def section(node, incoming):
                    calls.append("section")
                    return await section_execute(node, incoming)

                executor, plan = runtime()
                with patch.object(PrepareTimeAdvanceNode, "execute", advance), patch.object(PrepareTimeSectionNode, "execute", section):
                    await executor.run_invocation(plan, key, PrepareTimeChangesNode.id, PlanRevision("1"), fresh,
                        owner="after", workers=1, invocation_limit=10)
                final = await CheckpointCodec.restore((await fresh.load(key)).blob, plan)
                self.assertEqual(calls, [phase.value])
                self.assertEqual(len(final.records), 2 if phase is TimeAdvanceCallerPhase.ADVANCE else 3)
                terminal = final.records[final.root]
                self.assertEqual(terminal.status, "SUCCEEDED")
                actual = PrepareTimeChangesOutput.model_validate_json(terminal.terminal_payload()).value
                self.assertIs(type(actual), type(expected))
                self.assertEqual(actual, expected)
                if phase is TimeAdvanceCallerPhase.ADVANCE:
                    self.assertNotIn(PrepareTimeSectionNode.id, {record.node_id for record in final.records.values()})
