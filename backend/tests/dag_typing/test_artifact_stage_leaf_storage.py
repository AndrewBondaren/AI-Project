"""Independent Engine leaf with real storage authority; no workflow or inter-CALL transport."""
import unittest
from unittest.mock import create_autospec

from app.application.artifacts.logging.artifactLog import ArtifactLifecycleLog
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.artifactDescriptor import ArtifactDescriptorBuilder
from app.application.artifacts.staging.artifactInputAdmission import ArtifactInputAdmission
from app.application.artifacts.staging.artifactOpenPipeline import ArtifactStageOpenPipeline
from app.application.artifacts.staging.artifactReservationVerifier import ArtifactReservationVerifier
from app.application.artifacts.staging.artifactStageWriter import ArtifactStageWriter
from app.application.artifacts.staging.stageAttemptService import StageAttemptService
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.dag.context.dagContext import DAGContext
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.dataModel.artifacts.staging.stageAttempt import (
    StageBinding, StageBeginInput, StageRecoveryInput, StageAttemptAllowed, StageConfirmed,
    ArtifactStageAdmissionFailure, StageAdmissionCode,
)
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInput
from app.dataModel.engine.dag.artifacts.stageArtifact import StageInput, StageArtifactError
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from tests.snapshotCore.support.artifactFixtures import adapters, preparing
from tests.snapshotCore.support.artifactLeafRegistration import TestStageArtifactNode, STAGE_CONTRACT, register_artifact_leaves
from tests.snapshotCore.support.fakeSection import FakePrepared
from tests.snapshotCore.support.fixtures import live_database, run_async
from tests.snapshotCore.storage.artifacts.test_authorized_stage_route import RowsBackend


class StageLeafStorageTests(unittest.TestCase):
    def test_real_stage_seals_drains_and_rejects_consumed_permit_without_second_write(self):
        async def check():
            async with live_database() as bundle:
                catalog, _ = adapters(bundle)
                scopes = catalog._scopes
                drain = SqliteStageExecutionDrain(scopes.access)
                leases = SqliteArtifactLeases(scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=drain)
                attempts = SqliteStageAttemptStore(scopes, bundle[-1], catalog, stage_drain=drain)
                service = StageAttemptService(attempts)
                backend = RowsBackend(leases)
                try:
                    formats = ArtifactFormatRegistryBinding()
                    formats.register(backend.contract, backend)
                    builder = ArtifactDescriptorBuilder(backend.contract, 1, formats)
                    content = FakePrepared(values=(2, 5))
                    prepared = builder.prepare(content)
                    lease = await preparing(bundle)
                    binding = StageBinding(stage_id="leaf-storage", lease=lease, artifact=prepared.descriptor)
                    allowed = await service.begin(StageBeginInput(binding=binding))
                    self.assertIsInstance(allowed, StageAttemptAllowed)
                    log = create_autospec(ArtifactLifecycleLog, instance=True)
                    writer = ArtifactStageWriter(backend.contract, formats, catalog, leases, log,
                        attempts=attempts, verifier=ArtifactReservationVerifier(formats, leases))
                    node = TestStageArtifactNode(id=TestStageArtifactNode.id,
                        pipeline=ArtifactStageOpenPipeline(ArtifactInputAdmission(backend.contract), builder, writer))
                    request = StageInput[FakePrepared](request=ArtifactAuthorizedStageInput[FakePrepared](
                        permit=allowed.permit, prepared=prepared))
                    registry = NodeRegistry()
                    register_artifact_leaves(registry)
                    context = DAGContext(ExecutionId("stage-storage-test"), registry)
                    runner = NodeRunner(ContractValidator(), NodeValidator())

                    async def invoke():
                        identity = context.begin_attempt(node.id, PlanRevision("stage-storage-plan"))
                        result = await runner.run(node, context.read_view(node.id), identity,
                            registry.get(node.id, STAGE_CONTRACT), PythonNodeExecutor(), explicit_input=request)
                        context.close_attempt(identity)
                        return result

                    result = await invoke()
                    self.assertEqual(result.status, NodeStatus.SUCCESS, result.diagnostics)
                    self.assertEqual(result.output.value, prepared.descriptor)
                    self.assertIs(request.request.prepared, prepared)
                    self.assertIs(backend.seen, content)
                    self.assertTrue(await catalog.is_sealed(result.output.value))
                    await backend.verify(result.output.value)
                    confirmed = await service.recover(StageRecoveryInput(binding=binding, generation=1))
                    self.assertIsInstance(confirmed, StageConfirmed)
                    self.assertEqual(confirmed.binding, binding)
                    self.assertEqual(confirmed.completed_generation, 1)
                    async with scopes.read_scope() as read:
                        self.assertTrue(await drain.is_drained(read, lease.operation_id))
                    # A separate explicit test invocation, not an automatic retry policy.
                    refused = await invoke()
                    self.assertEqual(refused.status, NodeStatus.FAILED)
                    self.assertEqual(refused.error, StageArtifactError(error=ArtifactStageAdmissionFailure(
                        permit=allowed.permit, code=StageAdmissionCode.GENERATION_COMPLETED)))
                    self.assertIsNone(refused.output)
                    self.assertEqual(backend.connection.execute("SELECT count(*) FROM body").fetchone()[0], 2)
                    log.emit.assert_called_once()
                finally:
                    backend.connection.close()
        run_async(check())
