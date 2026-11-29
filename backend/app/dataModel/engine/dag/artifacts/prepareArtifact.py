"""Named DAG boundary for the public artifact preparation operation."""
from typing import Annotated
from pydantic import BaseModel, ConfigDict
from app.dataModel.artifacts.staging.preparedArtifact import ArtifactInstanceSchema, ArtifactPrepareStageInput, PreparedArtifact
from app.dataModel.artifacts.staging.inputErrors import ArtifactInputError
from app.dataModel.engine.dag.errors.nodeError import NodeError


class PrepareArtifactInput[C: bytes | BaseModel](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    request: ArtifactPrepareStageInput[C]


class PrepareArtifactOutput[C: bytes | BaseModel](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: Annotated[PreparedArtifact[C], ArtifactInstanceSchema]


class PrepareArtifactError(NodeError):
    error: ArtifactInputError
