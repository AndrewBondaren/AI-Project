"""In-memory request for fenced artifact staging."""

from pydantic import BaseModel, ConfigDict
from typing import Annotated
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.staging.preparedArtifact import ArtifactInstanceSchema, PreparedArtifact, PreparedArtifactBase
from app.dataModel.artifacts.staging.stageAttempt import StageAttemptPermit


class ArtifactStageInputBase(BaseModel):
    """Named diagnostic root, independent of the runtime payload specialization."""
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="never")
    lease: OperationLeaseRef
    prepared: PreparedArtifactBase


class ArtifactStageInput[C: bytes | BaseModel](ArtifactStageInputBase):
    prepared: Annotated[PreparedArtifact[C], ArtifactInstanceSchema]


class ArtifactAuthorizedStageInputBase(BaseModel):
    """Named authorized diagnostic root; no duplicated lease field."""
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="always")
    permit: StageAttemptPermit
    prepared: PreparedArtifactBase


class ArtifactAuthorizedStageInput[C: bytes | BaseModel](ArtifactAuthorizedStageInputBase):
    prepared: Annotated[PreparedArtifact[C], ArtifactInstanceSchema]
