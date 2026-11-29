"""Local POJO/leaf boundaries, not an Engine inter-CALL identity proof."""
import asyncio
import unittest
from unittest.mock import create_autospec
from pydantic import ValidationError
from app.application.artifacts.staging.artifactOpenPipeline import ArtifactPrepareStageOpenPipeline, ArtifactStageOpenPipeline
from app.application.artifacts.staging.artifactInputAdmission import ArtifactInputAdmission
from app.application.artifacts.staging.artifactDescriptor import ArtifactDescriptorBuilder
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.stageErrors import ArtifactInputRejected
from app.application.artifacts.staging.stageAttemptErrors import ArtifactStageInputRejected, StageBindingRejected, ArtifactStageAdmissionRejected
from app.application.artifacts.lifecycle.leaseErrors import ArtifactLeaseRefused
from app.application.artifacts.errors import ArtifactCodecError, ArtifactLiveDrainError, ArtifactLiveDrainUnknown
from app.application.publication.errors import UnknownCommitOutcome
from app.application.engine.nodes.artifacts.prepareArtifactNode import PrepareArtifactNode
from app.application.engine.nodes.artifacts.stage.stageArtifactNode import StageArtifactNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.engine.dag.artifacts.prepareArtifact import PrepareArtifactInput, PrepareArtifactOutput, PrepareArtifactError
from app.dataModel.engine.dag.artifacts.stageArtifact import StageInput, StageArtifactError
from app.dataModel.artifacts.staging.preparedArtifact import ArtifactPrepareStageInput
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInput
from app.dataModel.artifacts.staging.stageAttempt import StageAttemptPermit, StageBinding, StageBindingConflict, ArtifactStageAdmissionFailure, StageAdmissionCode
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.lifecycle.leaseFailure import ArtifactLeaseFailure, ArtifactLeaseRequirement, ArtifactLeaseFailureCode
from tests.snapshotCore.support.fakeSection import FakePrepared
from tests.snapshotCore.storage.artifacts.test_authorized_stage_route import RowsBackend
from tests.snapshotCore.support.artifactLeafRegistration import (
    TestPrepareArtifactNode, TestStageArtifactNode, PREPARE_CONTRACT, STAGE_CONTRACT, register_artifact_leaves,
)
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.application.engine.runtime.dag.context.dagContext import DAGContext
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.nodeStatus import NodeStatus


class PrepareStageLeafBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def run_independent_leaf(self, node, request, contract):
        registry = NodeRegistry()
        register_artifact_leaves(registry)
        catalog = DAGContext(ExecutionId("artifact-leaf-test"), registry)
        identity = catalog.begin_attempt(node.id, PlanRevision("test-plan"))
        return await NodeRunner(ContractValidator(), NodeValidator()).run(
            node, catalog.read_view(node.id), identity, registry.get(node.id, contract),
            PythonNodeExecutor(), explicit_input=request)

    async def test_real_runner_prepare_and_independent_stage_keep_local_identity(self):
        prepare = TestPrepareArtifactNode(id=TestPrepareArtifactNode.id,
            pipeline=ArtifactPrepareStageOpenPipeline(self.admission, self.builder),
            output_type=PrepareArtifactOutput[FakePrepared])
        outcome = await self.run_independent_leaf(prepare,
            PrepareArtifactInput[FakePrepared](request=self.prepare_request), PREPARE_CONTRACT)
        self.assertEqual(outcome.status, NodeStatus.SUCCESS)
        self.assertIs(outcome.output.value.content, self.content)
        # Independent explicit input, deliberately not a simulated inter-CALL edge.
        pipeline = create_autospec(ArtifactStageOpenPipeline, instance=True)
        pipeline.stage.return_value = self.prepared.descriptor
        stage = TestStageArtifactNode(id=TestStageArtifactNode.id, pipeline=pipeline)
        outcome = await self.run_independent_leaf(stage, StageInput[FakePrepared](request=self.request), STAGE_CONTRACT)
        self.assertEqual(outcome.status, NodeStatus.SUCCESS)
        self.assertEqual(outcome.output.value, self.prepared.descriptor)
        pipeline.stage.assert_awaited_once()
        self.assertIs(pipeline.stage.call_args.args[0].prepared, self.prepared)
        self.assertIs(pipeline.stage.call_args.args[0].prepared.content, self.content)

    async def test_real_runner_preserves_declared_stage_payload_and_rejects_forged_input_before_call(self):
        failure = ArtifactStageAdmissionRejected(ArtifactStageAdmissionFailure(
            permit=self.request.permit, code=StageAdmissionCode.GENERATION_ACTIVE))
        pipeline = create_autospec(ArtifactStageOpenPipeline, instance=True)
        pipeline.stage.side_effect = failure
        node = TestStageArtifactNode(id=TestStageArtifactNode.id, pipeline=pipeline)
        outcome = await self.run_independent_leaf(node, StageInput[FakePrepared](request=self.request), STAGE_CONTRACT)
        self.assertEqual(outcome.status, NodeStatus.FAILED)
        self.assertEqual(outcome.error, StageArtifactError(error=failure.error))
        self.assertIsNone(outcome.output)
        pipeline.stage.assert_awaited_once()
        pipeline.stage.reset_mock()
        forged = StageInput[FakePrepared](request=self.request).model_copy(update={"request": "invalid"})
        outcome = await self.run_independent_leaf(node, forged, STAGE_CONTRACT)
        self.assertEqual(outcome.status, NodeStatus.FAILED)
        self.assertIsNone(outcome.output)
        pipeline.stage.assert_not_called()

    def test_finite_test_registration_accepts_concrete_leaf_contracts(self):
        registry = NodeRegistry()
        register_artifact_leaves(registry)
        prepare = TestPrepareArtifactNode(id=TestPrepareArtifactNode.id,
            pipeline=ArtifactPrepareStageOpenPipeline(self.admission, self.builder),
            output_type=PrepareArtifactOutput[FakePrepared])
        stage = TestStageArtifactNode(id=TestStageArtifactNode.id,
            pipeline=create_autospec(ArtifactStageOpenPipeline, instance=True))
        registry.get(prepare.id, PREPARE_CONTRACT).validate_node(prepare)
        registry.get(stage.id, STAGE_CONTRACT).validate_node(stage)
        self.assertEqual(len(registry.ids()), 2)

    def setUp(self):
        # Reuse the owning fixture's format; no storage write or authority is mocked as success.
        self.backend = RowsBackend(None)
        self.addCleanup(self.backend.connection.close)
        registry = ArtifactFormatRegistryBinding()
        registry.register(self.backend.contract, self.backend)
        self.admission = ArtifactInputAdmission(self.backend.contract)
        self.builder = ArtifactDescriptorBuilder(self.backend.contract, 1, registry)
        self.content = FakePrepared(values=(2, 5))
        self.prepare_request = ArtifactPrepareStageInput[FakePrepared](content=self.content)
        self.prepared = self.builder.prepare(self.content)
        lease = OperationLeaseRef(operation_id="operation", world_uid="world", kind=OperationKind.PACK_ACTIVATION,
            preparation_fingerprint="0" * 64, fence=1)
        self.binding = StageBinding(stage_id="boundary", lease=lease, artifact=self.prepared.descriptor)
        self.request = ArtifactAuthorizedStageInput[FakePrepared](
            permit=StageAttemptPermit(binding=self.binding, generation=1), prepared=self.prepared)

    async def test_prepare_real_admission_and_local_stage_boundary_identity(self):
        pipeline = ArtifactPrepareStageOpenPipeline(self.admission, self.builder)
        node = PrepareArtifactNode[FakePrepared](id=NodeId("test.prepare"), pipeline=pipeline,
            output_type=PrepareArtifactOutput[FakePrepared])
        output = await node.execute(PrepareArtifactInput[FakePrepared](request=self.prepare_request))
        prepared = output.value
        self.assertIs(prepared.content, self.content)
        self.assertIs(PrepareArtifactOutput[FakePrepared].model_validate(output).value, prepared)
        request = ArtifactAuthorizedStageInput[FakePrepared](permit=self.request.permit, prepared=prepared)
        wrapped = StageInput[FakePrepared](request=request)
        checked = StageInput[FakePrepared].model_validate(wrapped)
        self.assertIs(checked.request.prepared, prepared)
        self.assertIs(self.admission.authorized_stage(checked.request).prepared, prepared)
        pipeline = create_autospec(ArtifactStageOpenPipeline, instance=True)
        pipeline.stage.return_value = prepared.descriptor
        result = await StageArtifactNode[FakePrepared](id=NodeId("test.stage"), pipeline=pipeline).execute(checked)
        pipeline.stage.assert_awaited_once()
        self.assertIs(pipeline.stage.call_args.args[0].prepared, prepared)
        self.assertIs(pipeline.stage.call_args.args[0].prepared.content, self.content)
        self.assertEqual(result.value, prepared.descriptor)

    async def test_prepare_exact_call_and_error_mapping(self):
        pipeline = create_autospec(ArtifactPrepareStageOpenPipeline, instance=True)
        pipeline.prepare_stage.return_value = self.prepared
        node = PrepareArtifactNode[FakePrepared](id=NodeId("test.prepare"), pipeline=pipeline,
            output_type=PrepareArtifactOutput[FakePrepared])
        wrapped = PrepareArtifactInput[FakePrepared](request=self.prepare_request)
        self.assertIs((await node.execute(wrapped)).value, self.prepared)
        pipeline.prepare_stage.assert_called_once_with(self.prepare_request)
        with self.assertRaises(ArtifactInputRejected) as caught:
            self.admission.prepare(self.prepare_request.model_copy(update={"content": b"wrong"}))
        failure = caught.exception
        pipeline.prepare_stage.reset_mock()
        pipeline.prepare_stage.side_effect = failure
        with self.assertRaises(PythonNodeError) as mapped:
            await node.execute(wrapped)
        self.assertEqual(mapped.exception.error, PrepareArtifactError(error=failure.error))
        self.assertIs(mapped.exception.__cause__, failure)
        pipeline.prepare_stage.assert_called_once()

    async def test_stage_exact_declared_error_roster(self):
        bad = self.request.model_copy(update={"prepared": self.prepared.model_copy(update={"content": b"wrong"})})
        with self.assertRaises(ArtifactStageInputRejected) as caught:
            self.admission.authorized_stage(bad)
        failures = (
            caught.exception,
            StageBindingRejected(StageBindingConflict(requested=self.binding, registered=self.binding.model_copy(
                update={"artifact": self.prepared.descriptor.model_copy(update={"nbytes": 1})}))),
            ArtifactStageAdmissionRejected(ArtifactStageAdmissionFailure(permit=self.request.permit, code=StageAdmissionCode.GENERATION_ACTIVE)),
            ArtifactLeaseRefused(ArtifactLeaseFailure(lease=self.binding.lease, requirement=ArtifactLeaseRequirement.WRITABLE,
                code=ArtifactLeaseFailureCode.ADMISSION_CLOSED)),
        )
        for failure in failures:
            with self.subTest(carrier=type(failure).__name__):
                pipeline = create_autospec(ArtifactStageOpenPipeline, instance=True)
                pipeline.stage.side_effect = failure
                with self.assertRaises(PythonNodeError) as caught:
                    await StageArtifactNode[FakePrepared](id=NodeId("test.stage"), pipeline=pipeline).execute(StageInput[FakePrepared](request=self.request))
                payload = failure.failure if isinstance(failure, ArtifactLeaseRefused) else failure.error
                self.assertEqual(caught.exception.error, StageArtifactError(error=payload))
                self.assertIs(caught.exception.__cause__, failure)
                pipeline.stage.assert_awaited_once()

    async def test_nonbusiness_failures_propagate_without_retry(self):
        for failure in (ArtifactCodecError("codec"), ArtifactLiveDrainError("drain"), ArtifactLiveDrainUnknown("drain unknown"),
                        UnknownCommitOutcome("unknown"), asyncio.CancelledError()):
            for prepare in (True, False):
                pipeline = create_autospec(ArtifactPrepareStageOpenPipeline if prepare else ArtifactStageOpenPipeline, instance=True)
                method = pipeline.prepare_stage if prepare else pipeline.stage
                method.side_effect = failure
                node = (PrepareArtifactNode[FakePrepared](id=NodeId("test.prepare"), pipeline=pipeline, output_type=PrepareArtifactOutput[FakePrepared])
                        if prepare else StageArtifactNode[FakePrepared](id=NodeId("test.stage"), pipeline=pipeline))
                request = PrepareArtifactInput[FakePrepared](request=self.prepare_request) if prepare else StageInput[FakePrepared](request=self.request)
                with self.assertRaises(type(failure)) as caught:
                    await node.execute(request)
                self.assertIs(caught.exception, failure)
                method.assert_called_once()

    def test_forged_prepared_content_is_rejected_at_output_and_stage_wrappers(self):
        forged = self.prepared.model_copy(update={"content": self.content.model_copy(update={"values": ("bad",)})})
        with self.assertRaises(ValidationError):
            PrepareArtifactOutput[FakePrepared](value=forged)
        with self.assertRaises(ValidationError):
            StageInput[FakePrepared](request=self.request.model_copy(update={"prepared": forged}))
