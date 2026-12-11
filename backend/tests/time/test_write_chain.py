"""Real Engine CALL evidence for the closed Time write transport."""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from pydantic import ValidationError
from app.application.engine.nodes.time.prepareTimeAdvanceNode import PrepareTimeAdvanceNode
from app.application.engine.nodes.time.prepareTimeSectionNode import PrepareTimeSectionNode
from app.application.engine.nodes.time.prepareTimeChangesNode import PrepareTimeChangesNode
from app.application.engine.nodes.time import registration
from app.application.engine.nodes.time.writeTimeChangesNode import WriteTimeChangesNode
from app.application.engine.nodes.patchSet.assembleTimePatchSetNode import AssembleTimePatchSetNode
from app.application.engine.nodes.snapshot.applyTimeSnapshotNode import ApplyTimeSnapshotNode
from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.application.time.composition.factory import make_time_advance_pipeline
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.composition.snapshotTime.contracts import TimePatchSetAssemblyInput, TimePatchSet, TimeSnapshotApplyResult
from app.composition.snapshotTime.nodeContracts import TimeWriteChangesInput, TimeWriteChangesOutput, TimeWriteChangesState
from app.composition.snapshotTime.nodeBinding import register_time_write_nodes
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationGraph
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from app.dataModel.time.results.errors import TimeAdvanceMustBePositive
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyRelationIssue, SnapshotApplyCode
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from tests.time.test_advance_caller import request, Paused
from tests.dag_typing.invocations.test_world_calls import (NodeRegistry, GraphBindings, GraphCompiler,
    GraphRuleState, DAGExecutor, NodeRunner, ContractValidator, NodeValidator)
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor


def write_request(duration=1, **changes):
    prepare = request(duration=duration)
    operands = dict(format_version=1, operation_id=prepare.operation_id, preparation_fingerprint="a" * 64,
        world_uid=prepare.base.publication.world_uid, timeline_id="t1", turn_id=1,
        expected_world=prepare.base.publication, expected_players=(), sections=())
    operands.update(changes)
    return TimeWriteChangesInput(request=prepare, assembly_input=TimePatchSetAssemblyInput(**operands))


def refused_apply():
    return TimeSnapshotApplyResult(category=SnapshotApplyOutcomeKind.CONFLICT, operation_id="op",
        request_fingerprint="b" * 64, committed=None, diagnostics=(SnapshotApplyRelationIssue(
            code=SnapshotApplyCode.WORLD_EXPECTATION_MISMATCH, section_key=None, player_uid=None, artifact=None),))


def runtime(snapshot, assembler=None):
    registry, bindings = NodeRegistry(), GraphBindings()
    pipeline = make_time_advance_pipeline()
    for cls, contract in ((PrepareTimeAdvanceNode, registration.PREPARE_TIME_ADVANCE_CONTRACT),
                          (PrepareTimeSectionNode, registration.PREPARE_TIME_SECTION_CONTRACT)):
        registry.register_python(cls, PythonNodeExecutor, contract)
        bindings.nodes[cls.id] = cls(pipeline=pipeline)
    registry.register_resumable(PrepareTimeChangesNode, PythonNodeExecutor, registration.PREPARE_TIME_CHANGES_CONTRACT)
    register_time_write_nodes(registry)
    nodes = (PrepareTimeChangesNode(), WriteTimeChangesNode(), ApplyTimeSnapshotNode(snapshot=snapshot),
        AssembleTimePatchSetNode(assembler=assembler or PatchSetAssembler(TimePatchSetAssemblyInput, TimePatchSet)))
    bindings.nodes.update({node.id: node for node in nodes})
    compiler = GraphCompiler(registry, bindings, compile_rules=lambda _: (), evaluate_rules=lambda *_: True)
    compiler.precompile()
    return DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()), {PythonNodeExecutor: PythonNodeExecutor()}), compiler.compile(
        GraphRuleState(), invocation_root=WriteTimeChangesNode.id)


async def run_chain(value, snapshot, assembler=None):
    executor, plan = runtime(snapshot, assembler)
    store, key = MemoryExecutionStore(), ExecutionId("time-write")
    result = await executor.run_invocation(plan, key, WriteTimeChangesNode.id, PlanRevision("1"), store,
        owner="test", workers=1, invocation_limit=20, input=value)
    graph = await CheckpointCodec.restore((await store.load(key)).blob, plan)
    return result, graph


class PauseWriteStore(MemoryExecutionStore):
    def __init__(self, stage):
        super().__init__()
        self.stage = stage

    async def checkpoint(self, claim, revision, status, blob):
        saved = await super().checkpoint(claim, revision, status, blob)
        graph = InvocationGraph.model_validate_json(blob)
        root = graph.records[graph.root]
        if root.status == "WAITING_CALLS" and root.continuation is not None:
            if TimeWriteChangesState.model_validate_json(root.continuation).stage == self.stage:
                raise Paused()
        return saved


class WriteChainTests(unittest.IsolatedAsyncioTestCase):
    async def test_calls_original_operands_and_owning_refusals(self):
        for value, expected in ((write_request(), TimeSnapshotApplyResult),
                (write_request(duration=0), TimeAdvanceMustBePositive),
                (write_request(world_uid="wrong", operation_id="other"), PatchSetAssemblyRefused)):
            with self.subTest(expected=expected):
                real = PatchSetAssembler(TimePatchSetAssemblyInput, TimePatchSet)
                assembly = Mock(side_effect=real.assemble)
                apply = AsyncMock(return_value=refused_apply())
                _, graph = await run_chain(value, SimpleNamespace(apply=apply), SimpleNamespace(assemble=assembly))
                root = graph.records[graph.root]
                self.assertEqual(root.status, "SUCCEEDED")
                output = TimeWriteChangesOutput.model_validate_json(root.terminal_payload()).value
                self.assertIs(type(output), expected)
                if expected is TimeAdvanceMustBePositive:
                    assembly.assert_not_called()
                else:
                    assembly.assert_called_once()
                    full = assembly.call_args.args[0]
                    self.assertEqual(full.model_dump(exclude={"sections"}), value.assembly_input.model_dump(exclude={"sections"}))
                    self.assertEqual(len(full.sections), 1)
                    self.assertEqual(full.sections[0].patches[0].proposal.base, value.request.base)
                    if isinstance(output, PatchSetAssemblyRefused):
                        self.assertEqual(output, real.assemble(full))
                        self.assertEqual(len(output.diagnostics), 2)
                        from app.dataModel.patch.validation.invariantDetails import PatchSetInvariantCode
                        from app.dataModel.fields.validatedFieldPath import ModelIdentity
                        self.assertEqual([issue.details.code for issue in output.diagnostics],
                            [PatchSetInvariantCode.WORLD_MISMATCH, PatchSetInvariantCode.PATCH_OPERATION_MISMATCH])
                        self.assertTrue(all(issue.path.root == ModelIdentity.of(TimePatchSetAssemblyInput)
                            for issue in output.diagnostics))
                if expected is TimeSnapshotApplyResult:
                    apply.assert_awaited_once()
                    self.assertIs(type(apply.call_args.args[0]), TimePatchSet)
                    self.assertEqual(len(graph.records), 6)
                else:
                    apply.assert_not_called()
                    self.assertNotIn(ApplyTimeSnapshotNode.id, {r.node_id for r in graph.records.values()})

    async def test_initial_q_python_json_and_state_validation(self):
        initial = write_request()
        from tests.time.test_public_apply import batch
        complete = TimePatchSetAssemblyInput.model_validate(batch(initial.request.base.publication).model_dump())
        for data in (dict(request=initial.request, assembly_input=complete),):
            with self.assertRaises(ValidationError):
                TimeWriteChangesInput(**data)
        import json
        wire = initial.model_dump(mode="json")
        wire["assembly_input"] = complete.model_dump(mode="json")
        with self.assertRaises(ValidationError):
            TimeWriteChangesInput.model_validate_json(json.dumps(wire))
        with self.assertRaises(ValidationError):
            TimeWriteChangesState.model_validate_json(json.dumps({"stage": "prepare", "request": wire}))

    async def test_executor_restart_from_each_stage(self):
        from app.application.publication.errors import UnknownCommitOutcome
        cases = (("prepare", "normal"), ("assemble", "normal"), ("apply", "normal"),
                 ("prepare", "refusal"), ("assemble", "refusal"), ("apply", "unknown"), ("apply", "cancel"))
        for stage, mode in cases:
            with self.subTest(stage=stage, mode=mode):
                apply = AsyncMock(return_value=refused_apply())
                if mode == "unknown":
                    apply.side_effect = UnknownCommitOutcome("after restore")
                elif mode == "cancel":
                    apply.side_effect = asyncio.CancelledError()
                snapshot = SimpleNamespace(apply=apply)
                executor, plan = runtime(snapshot)
                store, key = PauseWriteStore(stage), ExecutionId("restart")
                value = (write_request(duration=0) if stage == "prepare" and mode == "refusal" else
                         write_request(operation_id="other") if mode == "refusal" else write_request())
                with self.assertRaises(Paused):
                    await executor.run_invocation(plan, key, WriteTimeChangesNode.id, PlanRevision("1"), store,
                        owner="before", workers=1, invocation_limit=20, input=value)
                saved = await store.load(key)
                restored = await CheckpointCodec.restore(saved.blob, plan)
                state = TimeWriteChangesState.model_validate_json(restored.records[restored.root].continuation)
                self.assertEqual(state.request, value)
                self.assertEqual(state.stage, stage)
                fresh = MemoryExecutionStore()
                await fresh.create(key, saved.blob)
                executor, plan = runtime(snapshot)
                await executor.run_invocation(plan, key, WriteTimeChangesNode.id, PlanRevision("1"), fresh,
                    owner="after", workers=1, invocation_limit=20)
                final = await CheckpointCodec.restore((await fresh.load(key)).blob, plan)
                terminal = final.records[final.root]
                self.assertEqual(terminal.status, "FAILED" if mode == "unknown" else "CANCELLED" if mode == "cancel" else "SUCCEEDED")
                if mode == "refusal":
                    output = TimeWriteChangesOutput.model_validate_json(terminal.terminal_payload()).value
                    self.assertIs(type(output), TimeAdvanceMustBePositive if stage == "prepare" else PatchSetAssemblyRefused)
                    apply.assert_not_called()
                else:
                    self.assertEqual(len(final.records), 6)
                    apply.assert_awaited_once()
                    if mode != "normal":
                        self.assertIsNone(terminal.terminal)
