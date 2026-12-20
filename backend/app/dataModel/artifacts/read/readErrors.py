"""Local refusal types for pre-IO checks. No storage or cancellation failures."""

from typing import Literal, Self

from pydantic import Field, StrictInt, model_validator

from app.dataModel.artifacts.lifecycle.leaseFailure import ArtifactLeaseFailure, ArtifactLeaseRequirement
from app.dataModel.artifacts.read.groupRead import ArtifactGroupReadInput, PositiveLimit, _ReadValue
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.staging.inputErrors import ArtifactInputError
from app.dataModel.engine.dag.errors.nodeError import NodeError


class ArtifactReadUnavailable(_ReadValue, frozen=True):
    reason: Literal["NOT_AUTHORIZED", "UNSUPPORTED_FORMAT"]
    ref: ArtifactRef | None

    @model_validator(mode="after")
    def check_scope(self) -> Self:
        if (self.reason == "NOT_AUTHORIZED") != (self.ref is None):
            raise ValueError("authorization applies to the call, format to one ref")
        return self


class ArtifactReadByteBudgetExceeded(_ReadValue, frozen=True):
    ref: ArtifactRef | None
    actual_bytes: StrictInt
    limit_bytes: PositiveLimit

    @model_validator(mode="after")
    def exceeded(self) -> Self:
        if self.actual_bytes <= self.limit_bytes:
            raise ValueError("byte budget was not exceeded")
        return self


class ArtifactReadRowBudgetExceeded(_ReadValue, frozen=True):
    ref: ArtifactRef | None
    actual_rows: StrictInt
    limit_rows: PositiveLimit

    @model_validator(mode="after")
    def exceeded(self) -> Self:
        if self.actual_rows <= self.limit_rows:
            raise ValueError("row budget was not exceeded")
        return self


class ArtifactReadObjectBudgetExceeded(_ReadValue, frozen=True):
    actual_objects: StrictInt
    limit_objects: PositiveLimit

    @model_validator(mode="after")
    def exceeded(self) -> Self:
        if self.actual_objects <= self.limit_objects:
            raise ValueError("object budget was not exceeded")
        return self


type GroupReason = (
    ArtifactReadUnavailable | ArtifactReadByteBudgetExceeded | ArtifactReadRowBudgetExceeded
    | ArtifactReadObjectBudgetExceeded | ArtifactLeaseFailure
)


class ArtifactReadRefusal[Request, Reason](_ReadValue, frozen=True):
    request: Request
    reasons: tuple[Reason, ...] = Field(min_length=1)


class ArtifactGroupReadRefusal(ArtifactReadRefusal[ArtifactGroupReadInput, GroupReason], frozen=True):
    @model_validator(mode="after")
    def correlated(self) -> Self:
        refs = set(self.request.body_refs)
        total_bytes = sum(ref.nbytes for ref in refs)
        total_rows = sum(ref.row_count or 0 for ref in refs)
        limits = self.request.limits
        for reason in self.reasons:
            if isinstance(reason, ArtifactLeaseFailure):
                if reason.lease != self.request.lease or reason.requirement is not ArtifactLeaseRequirement.WRITABLE:
                    raise ValueError("expected WRITABLE failure of the requested lease")
            elif isinstance(reason, ArtifactReadObjectBudgetExceeded):
                if reason.actual_objects != len(refs) or reason.limit_objects > limits.max_objects:
                    raise ValueError("object count differs from request")
            elif reason.ref is not None and reason.ref not in refs:
                raise ValueError("failure refers to another artifact")
            elif isinstance(reason, ArtifactReadByteBudgetExceeded):
                actual = total_bytes if reason.ref is None else reason.ref.nbytes
                limit = limits.max_total_bytes if reason.ref is None else limits.max_bytes_per_ref
                if reason.actual_bytes != actual or reason.limit_bytes > limit:
                    raise ValueError("byte budget failure differs from request")
            elif isinstance(reason, ArtifactReadRowBudgetExceeded):
                rows = total_rows if reason.ref is None else reason.ref.row_count
                limit = limits.max_total_rows if reason.ref is None else limits.max_rows_per_ref
                if reason.actual_rows != rows or reason.limit_rows > limit:
                    raise ValueError("row budget failure differs from request")
        return self


class ArtifactGroupReadNodeError(NodeError):
    error: ArtifactInputError | ArtifactGroupReadRefusal
