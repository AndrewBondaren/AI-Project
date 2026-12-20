"""Value contract for a single grouped read. The request conveys no authority."""

from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.references import ArtifactFormatKey, ArtifactKind, ArtifactRef
from app.dataModel.patch.values import FormatVersion
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.encoding.canonicalCodec import content_digest


class _ReadValue(BaseModel, frozen=True):
    model_config = ConfigDict(strict=True, extra="forbid", revalidate_instances="always")


type PositiveLimit = Annotated[StrictInt, Field(gt=0)]


class ArtifactGroupReadLimits(_ReadValue, frozen=True):
    max_objects: PositiveLimit
    max_bytes_per_ref: PositiveLimit
    max_rows_per_ref: PositiveLimit
    max_total_bytes: PositiveLimit
    max_total_rows: PositiveLimit


class ArtifactGroupReadInput(_ReadValue, frozen=True):
    lease: OperationLeaseRef
    body_refs: tuple[ArtifactRef, ...] = Field(min_length=1)
    limits: ArtifactGroupReadLimits

    def unique_refs(self) -> tuple[ArtifactRef, ...]:
        return tuple(dict.fromkeys(self.body_refs))


def conflicting_indices(refs: tuple[ArtifactRef | None, ...]) -> tuple[tuple[int, int], ...]:
    seen: dict[tuple[ArtifactKind, ArtifactFormatKey, FormatVersion, RevisionHex], int] = {}
    conflicts: list[tuple[int, int]] = []
    for index, ref in enumerate(refs):
        if ref is None:
            continue
        key = ref.kind, ref.format_key, ref.format_version, ref.content_hash
        first = seen.setdefault(key, index)
        if refs[first] != ref:
            conflicts.append((first, index))
    return tuple(conflicts)


class ArtifactBlobValue(_ReadValue, frozen=True):
    model_config = ConfigDict(ser_json_bytes="base64", val_json_bytes="base64")

    ref: ArtifactRef
    payload: bytes

    @model_validator(mode="after")
    def exact_blob(self) -> Self:
        if self.ref.kind is not ArtifactKind.BLOB:
            raise ValueError("expected a BLOB reference")
        if len(self.payload) != self.ref.nbytes or content_digest(self.payload).hex() != self.ref.content_hash:
            raise ValueError("payload differs from the BLOB descriptor")
        return self


class ArtifactGroupReadOutput(_ReadValue, frozen=True):
    request: ArtifactGroupReadInput
    values: tuple[ArtifactBlobValue, ...]

    @model_validator(mode="after")
    def exact_result(self) -> Self:
        refs = self.request.unique_refs()
        if conflicting_indices(refs) or tuple(value.ref for value in self.values) != refs:
            raise ValueError("expected exactly one value per full ref in first occurrence order")
        limits = self.request.limits
        if (len(refs) > limits.max_objects or any(ref.nbytes > limits.max_bytes_per_ref for ref in refs)
                or sum(ref.nbytes for ref in refs) > limits.max_total_bytes):
            raise ValueError("result exceeds the requested BLOB budget")
        return self
