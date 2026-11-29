import unittest
from unittest.mock import create_autospec
from pydantic import TypeAdapter, ValidationError
from app.dataModel.artifacts.references import ArtifactRef, ArtifactKind, ArtifactFormatRegistry
from app.dataModel.registryKey import RegistryKey
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.staging.preparedArtifact import PreparedArtifact
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInput
from app.dataModel.artifacts.staging.stageAttempt import (
    StageBinding, StageAttemptPermit, StageAttemptAllowed, StageAttemptResult,
    StageBindingConflict, ArtifactStageBindingIssue, ArtifactStageInputFailure,
)
from tests.snapshotCore.support.fakeSection import FakePrepared
from app.application.artifacts.contracts.formatBackend import ArtifactBackend, ArtifactFormatContract
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.artifactDescriptor import ArtifactDescriptorBuilder
from app.application.artifacts.staging.artifactInputAdmission import ArtifactInputAdmission
from app.application.artifacts.staging.stageAttemptErrors import ArtifactStageInputRejected
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInputBase
from app.dataModel.artifacts.staging.preparedArtifact import PreparedArtifactBase
from app.dataModel.fields.validatedFieldPath import ModelIdentity


class StageAttemptContractsTest(unittest.TestCase):
    def test_authorized_aggregation_and_descriptor_root(self):
        content = FakePrepared(values=(1,))
        contract = ArtifactFormatContract(key=RegistryKey[ArtifactFormatRegistry]("test.rows"),
            kind=ArtifactKind.SQL_ROWS, supported_versions=frozenset({1}), content_model=FakePrepared,
            encode=lambda value: value.model_dump_json().encode(), decode=lambda data, version: content,
            row_count=lambda value: len(value.values))
        backend = create_autospec(ArtifactBackend, instance=True)
        backend.contract = contract
        registry = ArtifactFormatRegistryBinding()
        registry.register(contract, backend)
        builder = ArtifactDescriptorBuilder(contract, 1, registry)
        prepared = builder.prepare(content)
        permit = StageAttemptPermit(binding=self.binding.model_copy(update={"artifact": prepared.descriptor}), generation=1)
        request = ArtifactAuthorizedStageInput[FakePrepared](permit=permit, prepared=prepared)
        admission = ArtifactInputAdmission(contract)
        self.assertIs(admission.authorized_stage(request), request)
        bad = prepared.model_copy(update={"content": b"wrong", "descriptor":
            prepared.descriptor.model_copy(update={"format_version": 2})})
        with self.assertRaises(ArtifactStageInputRejected) as caught:
            admission.authorized_stage(request.model_copy(update={"prepared": bad}))
        error = caught.exception.error
        self.assertIsNotNone(error.binding)
        self.assertEqual(tuple(issue.path.projection() for issue in error.fields.issues),
            (("prepared", "content"), ("prepared",)))
        self.assertEqual(error.fields.issues[0].path.root, ModelIdentity.of(ArtifactAuthorizedStageInputBase))
        self.assertEqual(error.fields.issues[0].path.segments[1].owner, ModelIdentity.of(PreparedArtifactBase))
        self.assertEqual(ArtifactStageInputFailure.model_validate_json(error.model_dump_json()), error)
        changed = prepared.model_copy(update={"descriptor": prepared.descriptor.model_copy(update={"nbytes": 999})})
        with self.assertRaises(ArtifactStageInputRejected) as caught:
            builder.check_authorized(changed)
        self.assertEqual(caught.exception.error.fields.issues[0].path.projection(), ("prepared", "descriptor"))
        self.assertEqual(caught.exception.error.fields.issues[0].path.root, ModelIdentity.of(ArtifactAuthorizedStageInputBase))

    def setUp(self):
        self.ref = ArtifactRef(kind=ArtifactKind.SQL_ROWS,
            format_key=RegistryKey[ArtifactFormatRegistry]("test.rows"), format_version=1,
            content_hash="0" * 64, nbytes=0, row_count=1)
        lease = OperationLeaseRef(operation_id="identity", world_uid="world",
            kind=OperationKind.PACK_ACTIVATION, preparation_fingerprint="0" * 64, fence=1)
        self.binding = StageBinding(stage_id="stage", lease=lease, artifact=self.ref)
        self.permit = StageAttemptPermit(binding=self.binding, generation=1)

    def test_roundtrip_and_generation_revalidation(self):
        adapter = TypeAdapter(StageAttemptResult)
        value = StageAttemptAllowed(permit=self.permit)
        self.assertEqual(adapter.validate_json(adapter.dump_json(value)), value)
        for generation in (0, -1, True, "1"):
            with self.subTest(generation=generation), self.assertRaises(ValidationError):
                StageAttemptAllowed(permit=self.permit.model_copy(update={"generation": generation}))

    def test_relations_reject_equal_operands_and_empty_aggregate(self):
        with self.assertRaises(ValidationError):
            StageBindingConflict(requested=self.binding, registered=self.binding)
        with self.assertRaises(ValidationError):
            ArtifactStageBindingIssue(permit=self.permit, descriptor=self.ref)
        with self.assertRaises(ValidationError):
            ArtifactStageInputFailure(fields=None, binding=None)

    def test_prepared_identity_and_forged_nested_input(self):
        content = FakePrepared(values=(1,))
        prepared = PreparedArtifact[FakePrepared](content=content, descriptor=self.ref)
        request = ArtifactAuthorizedStageInput[FakePrepared](permit=self.permit, prepared=prepared)
        self.assertIs(request.prepared, prepared)
        self.assertIs(request.prepared.content, content)
        checked = ArtifactAuthorizedStageInput[FakePrepared].model_validate(request, strict=True)
        self.assertIs(checked.prepared, prepared)
        self.assertIs(checked.prepared.content, content)
        with self.assertRaises(ValidationError):
            ArtifactAuthorizedStageInput[FakePrepared].model_validate(request.model_copy(update={
                "permit": self.permit.model_copy(update={"binding": self.binding.model_copy(update={
                    "lease": self.binding.lease.model_copy(update={"fence": 0})})})}), strict=True)
        forged = prepared.model_copy(update={"content": content.model_copy(update={"values": ("bad",)})})
        with self.assertRaises(ValidationError):
            ArtifactAuthorizedStageInput[FakePrepared](permit=self.permit, prepared=forged)
