"""Stage-attempt leaf boundaries; no production registration or workflow."""
import asyncio
import unittest
from unittest.mock import create_autospec

from app.application.artifacts.staging.stageAttemptService import StageAttemptService
from app.application.artifacts.staging.stageAttemptErrors import StageBindingRejected
from app.application.engine.nodes.artifacts.stage.beginArtifactStageNode import BeginArtifactStageNode
from app.application.engine.nodes.artifacts.stage.recoverArtifactStageNode import RecoverArtifactStageNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.dataModel.engine.dag.identity import NodeId, ContractId, ContractVersion
from app.dataModel.engine.dag.artifacts.stageAttemptNode import StageAttemptNodeOutput, StageAttemptNodeError
from app.dataModel.artifacts.staging.stageAttempt import (
    StageBeginInput, StageRecoveryInput, StageBinding, StageBindingConflict,
    StageAttemptAllowed, StageAttemptPermit, StageConfirmed, StageRecoveryUnresolved,
    StageRecoveryUnresolvedCode, StageRecoveryRefused, StageRecoveryRefusalCode,
)
from app.dataModel.artifacts.references import ArtifactRef, ArtifactKind, ArtifactFormatRegistry
from app.dataModel.registryKey import RegistryKey
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from tests.dag_typing.fixtures import FakeExecutor


class RegisteredBegin(BeginArtifactStageNode):
    id = NodeId("test.artifacts.begin")


class RegisteredRecover(RecoverArtifactStageNode):
    id = NodeId("test.artifacts.recover")


class ArtifactStageLeavesTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.binding = StageBinding(stage_id="stage", lease=OperationLeaseRef(
            operation_id="operation", world_uid="world", kind=OperationKind.PACK_ACTIVATION,
            preparation_fingerprint="0" * 64, fence=1), artifact=ArtifactRef(
                kind=ArtifactKind.SQL_ROWS, format_key=RegistryKey[ArtifactFormatRegistry]("test.rows"),
                format_version=1, content_hash="0" * 64, nbytes=0, row_count=1))

    def cases(self):
        return (
            (RegisteredBegin, StageBeginInput(binding=self.binding), "begin", "recover"),
            (RegisteredRecover, StageRecoveryInput(binding=self.binding, generation=1), "recover", "begin"),
        )

    async def test_registered_leaves_preserve_all_owning_results(self):
        results = (
            StageAttemptAllowed(permit=StageAttemptPermit(binding=self.binding, generation=1)),
            StageConfirmed(binding=self.binding, completed_generation=1),
            StageRecoveryRefused(binding=self.binding, code=StageRecoveryRefusalCode.ADMISSION_CLOSED, cancelled=None),
            StageRecoveryUnresolved(binding=self.binding, code=StageRecoveryUnresolvedCode.INSUFFICIENT_EVIDENCE),
        )
        for cls, request, method, other in self.cases():
            contract = NodeContract(type(request), StageAttemptNodeOutput,
                ContractId(str(cls.id)), ContractVersion("1"), (), error_types=(StageAttemptNodeError,))
            registry = NodeRegistry()
            registry.register_python(cls, FakeExecutor, contract)
            for result in results:
                with self.subTest(node=cls.__name__, result=result.kind):
                    service = create_autospec(StageAttemptService, instance=True)
                    getattr(service, method).return_value = result
                    node = cls(id=cls.id, service=service)
                    registry.get(cls.id, contract).validate_node(node)
                    output = await FakeExecutor().execute(node, request)
                    self.assertEqual(output.result, result)
                    self.assertEqual(StageAttemptNodeOutput.model_validate_json(output.model_dump_json()), output)
                    getattr(service, method).assert_awaited_once()
                    self.assertIs(getattr(service, method).call_args.args[0], request)
                    getattr(service, other).assert_not_called()

    async def test_declared_error_preserves_payload_and_cause(self):
        conflict = StageBindingConflict(requested=self.binding, registered=self.binding.model_copy(
            update={"artifact": self.binding.artifact.model_copy(update={"nbytes": 1})}))
        for cls, request, method, other in self.cases():
            service = create_autospec(StageAttemptService, instance=True)
            failure = StageBindingRejected(conflict)
            getattr(service, method).side_effect = failure
            with self.assertRaises(PythonNodeError) as caught:
                await cls(id=cls.id, service=service).execute(request)
            self.assertEqual(caught.exception.error.error, failure.error)
            self.assertIs(caught.exception.__cause__, failure)
            error = caught.exception.error
            self.assertEqual(StageAttemptNodeError.model_validate_json(error.model_dump_json()), error)
            getattr(service, method).assert_awaited_once()
            getattr(service, other).assert_not_called()

    async def test_runtime_failure_and_cancellation_are_not_retried_or_wrapped(self):
        for cls, request, method, other in self.cases():
            for failure in (RuntimeError("storage fault"), asyncio.CancelledError()):
                service = create_autospec(StageAttemptService, instance=True)
                getattr(service, method).side_effect = failure
                with self.assertRaises(type(failure)) as caught:
                    await cls(id=cls.id, service=service).execute(request)
                self.assertIs(caught.exception, failure)
                getattr(service, method).assert_awaited_once()
                getattr(service, other).assert_not_called()
