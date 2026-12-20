"""Grouped preflight and value correlation without an issuer or storage access."""

import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from pydantic import ValidationError

from app.application.artifacts.contracts.formatBackend import ArtifactFormatContract
from app.application.artifacts.read.groupRead import ArtifactGroupRead, ArtifactReadRejected
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.stageErrors import ArtifactInputRejected
from app.application.artifacts.storage.artifactLeases import IArtifactLeases
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.leaseFailure import (
    ArtifactLeaseFailure, ArtifactLeaseFailureCode, ArtifactLeaseRequirement,
)
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.read.groupRead import (
    ArtifactBlobValue, ArtifactGroupReadInput, ArtifactGroupReadLimits, ArtifactGroupReadOutput,
)
from app.dataModel.artifacts.read.readErrors import (
    ArtifactGroupReadNodeError, ArtifactGroupReadRefusal, ArtifactReadByteBudgetExceeded,
    ArtifactReadObjectBudgetExceeded, ArtifactReadRowBudgetExceeded, ArtifactReadUnavailable,
)
from app.dataModel.artifacts.references import ArtifactFormatRegistry, ArtifactKind, ArtifactRef
from app.dataModel.artifacts.staging.inputErrors import ArtifactInputIssue, ArtifactInputIssueCode
from app.dataModel.registryKey import RegistryKey
from app.dataModel.validation.importIssues.jsonFieldError import JsonFieldError
from app.dataModel.validation.importIssues.jsonValidationCode import JsonValidationCode
from app.encoding.canonicalCodec import content_digest
from app.storage.artifacts.blobBackend import ContentAddressedBlobBackend


def blob(data: bytes) -> ArtifactBlobValue:
    return ArtifactBlobValue(ref=ArtifactRef(kind=ArtifactKind.BLOB, format_key=RegistryKey("source.capture"),
        format_version=1, content_hash=content_digest(data).hex(), nbytes=len(data)), payload=data)


class GroupReadTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.a, self.b = blob(b"one"), blob(b"two")
        self.limits = ArtifactGroupReadLimits(max_objects=2, max_bytes_per_ref=3, max_rows_per_ref=3,
                                              max_total_bytes=6, max_total_rows=5)
        self.lease = OperationLeaseRef(operation_id="l", world_uid="world", kind=OperationKind.SNAPSHOT_APPLY,
                                      preparation_fingerprint="a" * 64, fence=1)
        self.request = ArtifactGroupReadInput(lease=self.lease, limits=self.limits,
                                              body_refs=(self.b.ref, self.a.ref, self.a.ref))
        self.registry = ArtifactFormatRegistryBinding()
        contract = ArtifactFormatContract[bytes](key=self.a.ref.format_key, kind=ArtifactKind.BLOB,
            supported_versions=frozenset({1}), content_model=bytes, encode=bytes, decode=lambda data, _: data)
        self.backend = ContentAddressedBlobBackend(Path.cwd(), contract, Mock(spec=IArtifactLeases))
        self.registry.register(contract, self.backend)

    async def refused(self, request: ArtifactGroupReadInput, trusted: ArtifactGroupReadLimits) -> ArtifactGroupReadRefusal:
        with patch.object(self.backend, "read_verified") as read, patch.object(self.backend, "verify") as verify:
            with self.assertRaises(ArtifactReadRejected) as raised:
                await ArtifactGroupRead(self.registry, trusted).read_verified(request)
            read.assert_not_called()
            verify.assert_not_called()
        refusal = raised.exception.refusal
        self.assertEqual(refusal.request, request)
        envelope = ArtifactGroupReadNodeError(error=refusal)
        self.assertEqual(ArtifactGroupReadNodeError.model_validate_json(envelope.model_dump_json()), envelope)
        return refusal

    def test_order_full_descriptor_and_payload(self) -> None:
        result = ArtifactGroupReadOutput(request=self.request, values=(self.b, self.a))
        self.assertEqual(result.request.body_refs, (self.b.ref, self.a.ref, self.a.ref))
        other = ArtifactBlobValue(ref=self.a.ref.model_copy(update={"format_version": 2}), payload=self.a.payload)
        for values in ((), (self.b,), (self.a, self.b), (self.b, self.b),
                       (self.b, self.a, self.a), (self.b, self.a, blob(b"x")), (self.b, other)):
            with self.subTest(values=values), self.assertRaises(ValidationError):
                ArtifactGroupReadOutput(request=self.request, values=values)
        for payload in (b"one!", b"two"):
            with self.assertRaises(ValidationError):
                ArtifactBlobValue(ref=self.a.ref, payload=payload)
        with self.assertRaises(ValidationError):
            ArtifactGroupReadInput(lease=self.lease, limits=self.limits, body_refs=())
        for value in (0, -1, True, 1.0, "1"):
            with self.assertRaises(ValidationError):
                ArtifactGroupReadLimits.model_validate({**self.limits.model_dump(), "max_objects": value})

    async def test_limits_and_untrusted_request(self) -> None:
        result = await self.refused(self.request, self.limits)
        self.assertEqual(result.reasons, (ArtifactReadUnavailable(reason="NOT_AUTHORIZED", ref=None),))
        small = self.limits.model_copy(update={"max_total_bytes": 5})
        for supplied, trusted in ((self.limits, small), (small, self.limits)):
            result = await self.refused(self.request.model_copy(update={"limits": supplied}), trusted)
            self.assertEqual(result.reasons, (ArtifactReadByteBudgetExceeded(
                ref=None, actual_bytes=6, limit_bytes=5),))
        result = await self.refused(self.request, self.limits.model_copy(update={
            "max_objects": 1, "max_bytes_per_ref": 2}))
        self.assertEqual(result.reasons, (
            ArtifactReadByteBudgetExceeded(ref=self.b.ref, actual_bytes=3, limit_bytes=2),
            ArtifactReadByteBudgetExceeded(ref=self.a.ref, actual_bytes=3, limit_bytes=2),
            ArtifactReadObjectBudgetExceeded(actual_objects=2, limit_objects=1)))

    async def test_rows_last_ref_and_descriptor_conflicts(self) -> None:
        row = self.a.ref.model_copy(update={"kind": ArtifactKind.SQL_ROWS, "row_count": 6})
        result = await self.refused(self.request.model_copy(update={"body_refs": (self.b.ref, row, row)}), self.limits)
        self.assertEqual(result.reasons, (
            ArtifactReadUnavailable(reason="UNSUPPORTED_FORMAT", ref=row),
            ArtifactReadRowBudgetExceeded(ref=row, actual_rows=6, limit_rows=3),
            ArtifactReadRowBudgetExceeded(ref=None, actual_rows=6, limit_rows=5)))
        refs = (self.b.ref, self.b.ref.model_copy(update={"nbytes": 1}), row, row.model_copy(update={"row_count": 2}))
        with patch.object(self.backend, "read_verified") as read, self.assertRaises(ArtifactInputRejected) as caught:
            await ArtifactGroupRead(self.registry, self.limits).read_verified(
                self.request.model_copy(update={"body_refs": refs}))
        read.assert_not_called()
        issues = caught.exception.error.issues
        self.assertEqual([(x.code, x.path.projection()) for x in issues if isinstance(x, ArtifactInputIssue)],
            [(ArtifactInputIssueCode.DESCRIPTOR_MISMATCH, ("body_refs", i)) for i in (1, 3)])

    async def test_revalidate_forged_nested_limits(self) -> None:
        limits = self.limits.model_copy(update={"max_objects": False, "max_total_rows": 0})
        with self.assertRaises(ArtifactInputRejected) as caught:
            await ArtifactGroupRead(self.registry, self.limits).read_verified(
                self.request.model_copy(update={"limits": limits}))
        self.assertEqual([x.path.projection() for x in caught.exception.error.issues if isinstance(x, JsonFieldError)],
                         [("limits", "max_objects"), ("limits", "max_total_rows")])

    async def test_invalid_keys_and_independent_conflict_preserve_positions(self) -> None:
        class MutableKey(RegistryKey[ArtifactFormatRegistry]):
            def __init__(self, value: str) -> None:
                self.items: list[str] = []

        for key in (None, RegistryKey[ArtifactFormatRegistry](""), MutableKey("source.capture")):
            invalid = self.a.ref.model_copy(update={"format_key": key})
            with self.subTest(key=key), self.assertRaises(ValidationError):
                ArtifactBlobValue(ref=invalid, payload=self.a.payload)
            refs = (self.b.ref, invalid, self.b.ref.model_copy(update={"nbytes": 1}))
            limits = self.limits.model_copy(update={"max_objects": False})
            request = self.request.model_copy(update={"body_refs": refs, "limits": limits})
            with patch.object(self.registry, "validate") as validate, self.assertRaises(ArtifactInputRejected) as caught:
                await ArtifactGroupRead(self.registry, self.limits).read_verified(request)
            validate.assert_not_called()
            error = caught.exception.error
            self.assertEqual(len(error.issues), 3)
            self.assertEqual([(x.code, x.path.projection()) for x in error.issues
                              if isinstance(x, (JsonFieldError, ArtifactInputIssue))], [
                (JsonValidationCode.SCHEMA_VIOLATION, ("body_refs", 1, "format_key")),
                (JsonValidationCode.SCHEMA_VIOLATION, ("limits", "max_objects")),
                (ArtifactInputIssueCode.DESCRIPTOR_MISMATCH, ("body_refs", 2)),
            ])
            envelope = ArtifactGroupReadNodeError(error=error)
            self.assertEqual(ArtifactGroupReadNodeError.model_validate_json(envelope.model_dump_json()), envelope)

    def test_refusal_carrier_revalidates_nested_reasons(self) -> None:
        reason = ArtifactReadUnavailable(reason="NOT_AUTHORIZED", ref=None)
        refusal = ArtifactGroupReadRefusal(request=self.request, reasons=(reason,))
        for reasons in ([], [reason], (reason.model_copy(update={"ref": self.a.ref}),)):
            with self.assertRaises(ValidationError):
                ArtifactReadRejected(refusal.model_copy(update={"reasons": reasons}))

    def test_lease_failure_is_bound_to_original_writable_lease(self) -> None:
        failure = ArtifactLeaseFailure(lease=self.lease, requirement=ArtifactLeaseRequirement.WRITABLE,
                                       code=ArtifactLeaseFailureCode.ADMISSION_CLOSED)
        refusal = ArtifactGroupReadRefusal(request=self.request, reasons=(failure,))
        self.assertEqual(ArtifactGroupReadRefusal.model_validate_json(refusal.model_dump_json()), refusal)
        for wrong in (failure.model_copy(update={"lease": self.lease.model_copy(update={"fence": 2})}),
                      ArtifactLeaseFailure(lease=self.lease, requirement=ArtifactLeaseRequirement.CLOSED,
                                           code=ArtifactLeaseFailureCode.ADMISSION_OPEN)):
            with self.assertRaises(ValidationError):
                ArtifactGroupReadRefusal(request=self.request, reasons=(wrong,))
