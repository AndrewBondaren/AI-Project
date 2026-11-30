"""Nested CALL evidence through the real Engine, with explicit public-port spies."""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.graphs.graphCompiler import GraphCompiler
from app.application.engine.runtime.dag.dagExecutor import DAGExecutor
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.application.worldSnapshot.errors import SnapshotPublicError
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationStatus
from app.dataModel.worldSnapshot.errors.publicFault import SnapshotPublicFault, SnapshotPublicOperation, SnapshotPublicFailureKind
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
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
from tests.lifecycle.support.writeChangesContracts import MockWriteChangesInput, MockWriteChangesOutput
from tests.lifecycle.support.snapshotContracts import MockAssemblyInput, MockPatchSet, MockSnapshotApplyResult
from tests.lifecycle import test_write_changes_orchestrators as scenarios


class WriteChangesEngineTests(unittest.IsolatedAsyncioTestCase):
    async def test_nested_success_refusal_error_and_cancellation(self):
        fixture = scenarios.WriteChangesOrchestratorTests()
        fixture.setUp()
        patch_set, preparation = fixture.patch_set, fixture.preparation
        fault = SnapshotPublicFault(operation=SnapshotPublicOperation.APPLY, kind=SnapshotPublicFailureKind.BUSY,
            operation_id=patch_set.operation_id, request_fingerprint=patch_set.preparation_fingerprint, input_issues=())
        apply_result = MockSnapshotApplyResult(category=SnapshotApplyOutcomeKind.REJECTED,
            operation_id=patch_set.operation_id, request_fingerprint=patch_set.preparation_fingerprint,
            committed=None, diagnostics=(SnapshotApplyRelationIssue(code=SnapshotApplyCode.DEPENDENCY_MISMATCH,
                section_key="mock.lifecycle", player_uid=None, artifact=None),))
        refusal = PatchSetAssembler(MockAssemblyInput, MockPatchSet).assemble(MockAssemblyInput(
            **{**patch_set.model_dump(), "sections": patch_set.sections * 2}))
        for case in ("success", "refusal", "error", "cancellation"):
            with self.subTest(case=case):
                registry, bindings = NodeRegistry(), GraphBindings()
                registry.register_python(SectionABNode, PythonNodeExecutor, SECTIONAB_CONTRACT)
                register_mock_write_leaves(registry)
                register_mock_write_orchestrators(registry)
                section = Mock(return_value=fixture.native)
                assembly = Mock(return_value=refusal if case == "refusal" else patch_set)
                apply = AsyncMock(return_value=apply_result)
                if case == "error":
                    apply.side_effect = SnapshotPublicError(fault)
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
                result = await asyncio.wait_for(executor.run_invocation(plan, key, WriteChangesNode.id,
                    PlanRevision("1"), store, owner="test", workers=1, invocation_limit=10,
                    input=MockWriteChangesInput(preparation=preparation)), timeout=20)
                graph = InvocationGraph.model_validate_json((await store.load(key)).blob)
                records = tuple(graph.records.values())
                section.assert_called_once()
                assembly.assert_called_once()
                self.assertEqual(sum(r.node_id == PrepareChangesNode.id for r in records), 1)
                self.assertEqual(sum(r.node_id == SectionABNode.id for r in records), 1)
                if case in ("refusal", "cancellation"):
                    apply.assert_not_called()
                    self.assertFalse(any(r.node_id == ApplySnapshotNode.id for r in records))
                else:
                    apply.assert_awaited_once()
                    self.assertEqual(apply.call_args.args[0], patch_set)
                expected = (InvocationStatus.FAILED if case == "error" else
                    InvocationStatus.CANCELLED if case == "cancellation" else InvocationStatus.SUCCEEDED)
                self.assertEqual(result.status, expected, result.diagnostics)
                if case in ("success", "refusal"):
                    output = MockWriteChangesOutput.model_validate_json(result.terminal)
                    self.assertEqual(output.value, refusal if case == "refusal" else apply_result)
