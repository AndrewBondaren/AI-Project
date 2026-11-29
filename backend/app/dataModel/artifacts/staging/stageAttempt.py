"""Artifact stage correlation and outcomes; structural permits are not authority."""

from enum import StrEnum
from typing import Annotated, Literal, Self
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.dataModel.identity.uid import EntityUid
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.staging.inputErrors import ArtifactInputError


class StageRecoveryRefusalCode(StrEnum):
    OPERATION_CANCELLED = "OPERATION_CANCELLED"
    ADMISSION_CLOSED = "ADMISSION_CLOSED"
    STALE_OPERATION_FENCE = "STALE_OPERATION_FENCE"
    STALE_STAGE_ATTEMPT = "STALE_STAGE_ATTEMPT"


class StageRecoveryUnresolvedCode(StrEnum):
    STAGE_UNTRACKED = "STAGE_UNTRACKED"
    ATTEMPT_NOT_QUIESCENT = "ATTEMPT_NOT_QUIESCENT"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class StageAdmissionCode(StrEnum):
    PERMIT_UNREGISTERED = "PERMIT_UNREGISTERED"
    GENERATION_STALE = "GENERATION_STALE"
    GENERATION_ACTIVE = "GENERATION_ACTIVE"
    GENERATION_COMPLETED = "GENERATION_COMPLETED"


class _StageRecord(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")


class StageBinding(_StageRecord):
    stage_id: EntityUid
    lease: OperationLeaseRef
    artifact: ArtifactRef


class StageBeginInput(_StageRecord):
    binding: StageBinding


class StageRecoveryInput(_StageRecord):
    binding: StageBinding
    generation: int = Field(gt=0, strict=True)


class StageAttemptPermit(_StageRecord):
    binding: StageBinding
    generation: int = Field(gt=0, strict=True)


class StageAttemptAllowed(_StageRecord):
    kind: Literal["allowed"] = "allowed"
    permit: StageAttemptPermit


class StageConfirmed(_StageRecord):
    kind: Literal["confirmed"] = "confirmed"
    binding: StageBinding
    completed_generation: int = Field(gt=0, strict=True)


class StageRecoveryRefused(_StageRecord):
    kind: Literal["refused"] = "refused"
    binding: StageBinding
    code: StageRecoveryRefusalCode
    cancelled: OperationCancelled | None

    @model_validator(mode="after")
    def cancellation_matches(self) -> Self:
        if (self.code is StageRecoveryRefusalCode.OPERATION_CANCELLED) != (self.cancelled is not None):
            raise ValueError("cancellation evidence must match refusal code")
        if self.cancelled is not None and self.cancelled.operation_id != self.binding.lease.operation_id:
            raise ValueError("cancellation belongs to another operation")
        return self


class StageRecoveryUnresolved(_StageRecord):
    kind: Literal["unresolved"] = "unresolved"
    binding: StageBinding
    code: StageRecoveryUnresolvedCode


StageAttemptResult = Annotated[
    StageAttemptAllowed | StageConfirmed | StageRecoveryRefused | StageRecoveryUnresolved,
    Field(discriminator="kind"),
]


class StageBindingConflict(_StageRecord):
    requested: StageBinding
    registered: StageBinding

    @model_validator(mode="after")
    def conflicting_binding(self) -> Self:
        if (self.requested.stage_id != self.registered.stage_id
                or self.requested.lease.operation_id != self.registered.lease.operation_id
                or self.requested == self.registered):
            raise ValueError("binding conflict requires the same key and unequal bindings")
        return self


class ArtifactStageAdmissionFailure(_StageRecord):
    permit: StageAttemptPermit
    code: StageAdmissionCode


class ArtifactStageBindingIssue(_StageRecord):
    permit: StageAttemptPermit
    descriptor: ArtifactRef

    @model_validator(mode="after")
    def different_artifact(self) -> Self:
        if self.permit.binding.artifact == self.descriptor:
            raise ValueError("binding issue requires different artifact descriptors")
        return self


class ArtifactStageInputFailure(_StageRecord):
    fields: ArtifactInputError | None
    binding: ArtifactStageBindingIssue | None

    @model_validator(mode="after")
    def nonempty(self) -> Self:
        if self.fields is None and self.binding is None:
            raise ValueError("stage input failure must contain an issue")
        return self
