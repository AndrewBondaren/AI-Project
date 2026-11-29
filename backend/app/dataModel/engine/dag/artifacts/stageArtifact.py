"""Authorized staging boundary; owning diagnostics are carried unchanged."""
from pydantic import BaseModel, ConfigDict
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInput
from app.dataModel.artifacts.staging.stageAttempt import (
    ArtifactStageInputFailure, StageBindingConflict, ArtifactStageAdmissionFailure,
)
from app.dataModel.artifacts.lifecycle.leaseFailure import ArtifactLeaseFailure
from app.dataModel.engine.dag.errors.nodeError import NodeError


class StageInput[C: bytes | BaseModel](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    request: ArtifactAuthorizedStageInput[C]


class StageArtifactOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: ArtifactRef


class StageArtifactError(NodeError):
    error: ArtifactStageInputFailure | StageBindingConflict | ArtifactStageAdmissionFailure | ArtifactLeaseFailure
