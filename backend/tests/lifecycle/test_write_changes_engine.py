"""Nested CALL evidence through the real Engine, with explicit public-port spies."""
import asyncio
import json
import unittest
from types import SimpleNamespace
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.fields.fieldRef import FieldRef
from app.dataModel.lifecycle.results.errors import LifecycleSectionRefused
from app.dataModel.lifecycle.results.issues import LifecycleRelationIssue, LifecycleRelationCode
from tests.lifecycle.support.mixedContracts import PrepareLifecycleSectionAB
from unittest.mock import Mock, AsyncMock
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.graphs.graphCompiler import GraphCompiler
from app.application.engine.runtime.dag.dagExecutor import DAGExecutor
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.application.worldSnapshot.errors import SnapshotPublicError, SnapshotOperationCancelledError
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled, OperationCancellationReason
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError, SnapshotOperationCancelledNodeError
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.diagnostics import ExecutionEventCode, ExecutionSeverity
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationStatus
from app.dataModel.worldSnapshot.errors.publicFault import SnapshotPublicFault, SnapshotPublicOperation, SnapshotPublicFailureKind
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.dataModel.worldSnapshot.results.apply import SnapshotCommitRefs
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyRelationIssue, SnapshotApplyCode
from tests.dag_typing.fixtures import GraphBindings, GraphRuleState
from tests.lifecycle.support.nodes.lifecycle.sectionABNode import SectionABNode
from tests.lifecycle.support.nodeContracts import SECTIONAB_CONTRACT, SectionNodeInputAB
from tests.lifecycle.support.nodes.patchSet.assemblePatchSetNode import AssemblePatchSetNode
from tests.lifecycle.support.nodes.snapshot.applySnapshotNode import ApplySnapshotNode
from tests.lifecycle.support.writeNodeBindings import register_mock_write_leaves
from tests.lifecycle.support.nodes.writeChanges.registration import register_mock_write_orchestrators
from tests.lifecycle.support.nodes.writeChanges.prepareChangesNode import PrepareChangesNode
from tests.lifecycle.support.nodes.writeChanges.writeChangesNode import WriteChangesNode
from tests.lifecycle.support.writeChangesContracts import MockWriteChangesInput, MockWriteChangesOutput, MockWriteChangesState
from tests.lifecycle.support.snapshotContracts import MockAssemblyInput, MockPatchSet, MockSnapshotApplyResult
from tests.lifecycle import test_write_changes_orchestrators as scenarios


class WriteChangesEngineTests(unittest.IsolatedAsyncioTestCase):
    async def test_nested_committed_rejected_refusal_error_and_cancellation(self):
        fixture = scenarios.WriteChangesOrchestratorTests()
        fixture.setUp()
        patch_set, preparation = fixture.patch_set, fixture.preparation
        fault = SnapshotPublicFault(operation=SnapshotPublicOperation.APPLY, kind=SnapshotPublicFailureKind.BUSY,
            operation_id=patch_set.operation_id, request_fingerprint=patch_set.preparation_fingerprint, input_issues=())
        apply_result = MockSnapshotApplyResult(category=SnapshotApplyOutcomeKind.REJECTED,
            operation_id=patch_set.operation_id, request_fingerprint=patch_set.preparation_fingerprint,
            committed=None, diagnostics=(SnapshotApplyRelationIssue(code=SnapshotApplyCode.DEPENDENCY_MISMATCH,
                section_key="mock.lifecycle", player_uid=None, artifact=None),))
        # Explicit public-port response fixture, not evidence of a storage commit.
        snapshot = WorldSnapshotRef(world_uid=patch_set.world_uid, timeline_id=patch_set.timeline_id,
            snapshot_id="test-committed-world")
        committed_result = MockSnapshotApplyResult(category=SnapshotApplyOutcomeKind.COMMITTED,
            operation_id=patch_set.operation_id, request_fingerprint=patch_set.preparation_fingerprint,
            committed=SnapshotCommitRefs(world_snapshot=snapshot, player_snapshots=(),
                publication=WorldPublicationRef(world_uid=patch_set.world_uid,
                    publication_id="test-committed-publication", pack_hash=patch_set.expected_world.pack_hash,
                    snapshot_head=snapshot, active_timeline_id=patch_set.timeline_id, gameplay_started=True)),
            diagnostics=())
        refusal = PatchSetAssembler(MockAssemblyInput, MockPatchSet).assemble(MockAssemblyInput(
            **{**patch_set.model_dump(), "sections": patch_set.sections * 2}))
        cancelled = OperationCancelled(operation_id=patch_set.operation_id,
            reason=OperationCancellationReason.REQUESTED)
        section_refusal = LifecycleSectionRefused(issues=(LifecycleRelationIssue(
            code=LifecycleRelationCode.COVERAGE_MISSING,
            path=CheckedPath.root(PrepareLifecycleSectionAB).field(FieldRef(
                lambda: PrepareLifecycleSectionAB, lambda r: r.domain_evidence)).freeze(),
            related_path=None, message="Test section refusal"),))
        for case in ("committed", "success", "refusal", "error", "cancellation",
                     "unknown", "infrastructure", "runtime", "durable_cancel", "apply_cancel", "section_refusal",
                     "section_cancel", "section_fault"):
            with self.subTest(case=case):
                registry, bindings = NodeRegistry(), GraphBindings()
                registry.register_python(SectionABNode, PythonNodeExecutor, SECTIONAB_CONTRACT)
                register_mock_write_leaves(registry)
                register_mock_write_orchestrators(registry)
                section = Mock(return_value=section_refusal if case == "section_refusal" else fixture.native)
                if case == "section_cancel":
                    section.side_effect = asyncio.CancelledError()
                elif case == "section_fault":
                    section.side_effect = RuntimeError("section failure")
                assembly = Mock(return_value=refusal if case == "refusal" else patch_set)
                expected_result = committed_result if case == "committed" else apply_result
                apply = AsyncMock(return_value=expected_result)
                if case == "error":
                    apply.side_effect = SnapshotPublicError(fault)
                elif case in ("unknown", "infrastructure"):
                    fault_kind = (SnapshotPublicFailureKind.OUTCOME_UNKNOWN if case == "unknown"
                        else SnapshotPublicFailureKind.INFRASTRUCTURE_FAILURE)
                    apply.side_effect = SnapshotPublicError(SnapshotPublicFault(
                        operation=SnapshotPublicOperation.APPLY, kind=fault_kind,
                        operation_id=patch_set.operation_id,
                        request_fingerprint=patch_set.preparation_fingerprint, input_issues=()))
                elif case == "runtime":
                    apply.side_effect = RuntimeError("test public port failure")
                elif case == "durable_cancel":
                    apply.side_effect = SnapshotOperationCancelledError(cancelled)
                elif case == "apply_cancel":
                    apply.side_effect = asyncio.CancelledError()
                elif case == "cancellation":
                    assembly.side_effect = asyncio.CancelledError()
                nodes = (
                    WriteChangesNode(), PrepareChangesNode(),
                    SectionABNode(ready_input=SectionNodeInputAB(request=preparation.section_request),
                        pipeline=SimpleNamespace(prepare_section=section)),
                    AssemblePatchSetNode(assembler=SimpleNamespace(assemble=assembly)),
                    ApplySnapshotNode(snapshot=SimpleNamespace(apply=apply)),
                )
                bindings.nodes.update({n.id: n for n in nodes})
                compiler = GraphCompiler(registry, bindings, compile_rules=lambda rules: (), evaluate_rules=lambda *_: True)
                compiler.precompile()
                plan = compiler.compile(GraphRuleState(), invocation_root=WriteChangesNode.id)
                executor = DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()),
                    {PythonNodeExecutor: PythonNodeExecutor()})
                store, key = MemoryExecutionStore(), ExecutionId("write-" + case)
                checkpoint = AsyncMock(wraps=store.checkpoint)
                store.checkpoint = checkpoint
                result = await asyncio.wait_for(executor.run_invocation(plan, key, WriteChangesNode.id,
                    PlanRevision("1"), store, owner="test", workers=1, invocation_limit=10,
                    input=MockWriteChangesInput(preparation=preparation)), timeout=20)
                graph = InvocationGraph.model_validate_json((await store.load(key)).blob)
                self.assertEqual(await CheckpointCodec.restore((await store.load(key)).blob, plan), graph)
                restored_stages = set()
                for saved in checkpoint.call_args_list:
                    restored = await CheckpointCodec.restore(saved.args[3], plan)
                    root = restored.records[restored.root]
                    if root.continuation is not None:
                        state = MockWriteChangesState.model_validate_json(root.continuation)
                        self.assertEqual(state.request.preparation, preparation)
                        restored_stages.add(state.stage)
                if case == "committed":
                    self.assertEqual(restored_stages, {"prepare", "assemble", "apply"})
                old = json.loads(graph.model_dump_json())
                for entry in old["registry"]:
                    if entry["node_id"] in (str(PrepareChangesNode.id), str(WriteChangesNode.id)):
                        entry["version"] = "1"
                        entry["continuation"][1] = "1"
                with self.assertRaises(RestoreFailure):
                    await CheckpointCodec.restore(json.dumps(old).encode(), plan)
                records = tuple(graph.records.values())
                section.assert_called_once()
                if case in ("section_refusal", "section_cancel", "section_fault"):
                    assembly.assert_not_called()
                    self.assertFalse(any(r.node_id == AssemblePatchSetNode.id for r in records))
                else:
                    assembly.assert_called_once()
                self.assertEqual(sum(r.node_id == PrepareChangesNode.id for r in records), 1)
                self.assertEqual(sum(r.node_id == SectionABNode.id for r in records), 1)
                if case in ("refusal", "cancellation", "section_refusal", "section_cancel", "section_fault"):
                    apply.assert_not_called()
                    self.assertFalse(any(r.node_id == ApplySnapshotNode.id for r in records))
                else:
                    apply.assert_awaited_once()
                    self.assertIs(type(apply.call_args.args[0]), MockPatchSet)
                    self.assertEqual(apply.call_args.args[0], patch_set)
                expected = (InvocationStatus.FAILED if case in (
                    "error", "unknown", "infrastructure", "runtime", "durable_cancel", "section_fault") else
                    InvocationStatus.CANCELLED if case in ("cancellation", "apply_cancel", "section_cancel") else InvocationStatus.SUCCEEDED)
                self.assertEqual(result.status, expected, result.diagnostics)
                for node in nodes:
                    self.assertLessEqual(sum(r.node_id == node.id for r in records), 1)
                if case in ("runtime", "apply_cancel"):
                    root = graph.records[graph.root]
                    child = next(r for r in records if r.node_id == ApplySnapshotNode.id)
                    self.assertEqual(len(records), 5)
                    self.assertEqual(child.execution_id, key)
                    self.assertEqual(root.execution_id, key)
                    self.assertEqual(child.caller_invocation_id, root.invocation_id)
                    self.assertEqual(child.call_key, "apply_snapshot")
                    self.assertEqual(child.caller_step, root.step_index - 1)
                    self.assertEqual(child.plan_revision, root.plan_revision)
                    self.assertEqual(child.attempt_counter, 1)
                    self.assertEqual(child.step_attempts, 1)
                    self.assertEqual(root.step_attempts, 1)
                    self.assertEqual(root.attempt_counter, root.step_index + 1)
                    self.assertIsNone(result.terminal)
                    for record in (root, child):
                        self.assertEqual(record.status, expected)
                        self.assertIsNone(record.terminal)
                        self.assertIsNone(record.error_index)
                    self.assertEqual(result.diagnostics, root.diagnostics)
                    if case == "runtime":
                        for record in (root, child):
                            self.assertEqual(len(record.diagnostics), 1)
                            diagnostic = record.diagnostics[0]
                            self.assertEqual(diagnostic.identity, record.identity())
                            self.assertEqual(diagnostic.status, NodeStatus.FAILED)
                            self.assertEqual(diagnostic.code, ExecutionEventCode.NODE_FINISHED)
                            self.assertEqual(diagnostic.severity, ExecutionSeverity.ERROR)
                    else:
                        self.assertEqual(root.diagnostics, ())
                        self.assertEqual(len(child.diagnostics), 1)
                        diagnostic = child.diagnostics[0]
                        self.assertEqual(diagnostic.identity, child.identity())
                        self.assertEqual(diagnostic.status, NodeStatus.CANCELLED)
                        self.assertEqual(diagnostic.code, ExecutionEventCode.CANCEL_OBSERVED)
                        self.assertIsNotNone(diagnostic.cancel_source)
                        self.assertIsNotNone(diagnostic.cancel_reason)
                if case in ("error", "unknown", "infrastructure", "durable_cancel"):
                    root = graph.records[graph.root]
                    child = next(r for r in records if r.node_id == ApplySnapshotNode.id)
                    self.assertEqual(child.caller_invocation_id, root.invocation_id)
                    self.assertEqual(child.call_key, "apply_snapshot")
                    self.assertEqual(child.execution_id, root.execution_id)
                    self.assertEqual(root.terminal, child.terminal)
                    self.assertEqual(root.terminal, result.terminal)
                    if case == "durable_cancel":
                        restored = SnapshotOperationCancelledNodeError.model_validate_json(root.terminal)
                        self.assertEqual(restored.outcome, cancelled)
                    else:
                        restored = SnapshotPublicNodeError.model_validate_json(root.terminal)
                        self.assertEqual(restored.fault, apply.side_effect.fault)
                if case in ("committed", "success", "refusal", "section_refusal"):
                    restored_root = graph.records[graph.root]
                    self.assertEqual(restored_root.terminal, result.terminal)
                    output = MockWriteChangesOutput.model_validate_json(restored_root.terminal)
                    self.assertEqual(output.value, section_refusal if case == "section_refusal" else
                        refusal if case == "refusal" else expected_result)
                if case == "committed":
                    self.assertIs(type(output.value), MockSnapshotApplyResult)
                    self.assertIs(output.value.category, SnapshotApplyOutcomeKind.COMMITTED)
                    self.assertEqual(output.value.committed, committed_result.committed)
                    self.assertEqual(len(records), 5)
                    for node in nodes:
                        matching = [record for record in records if record.node_id == node.id]
                        self.assertEqual(len(matching), 1)
                        self.assertEqual(matching[0].status, InvocationStatus.SUCCEEDED)
                    self.assertEqual(section.call_args.args[0], preparation.section_request)
                    self.assertEqual(assembly.call_args.args[0], MockAssemblyInput(**patch_set.model_dump()))
