"""Verification availability facts; no IO or publication decisions."""
from enum import StrEnum
from pydantic import BaseModel, ConfigDict
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.holders import ArtifactHolderRef


class ArtifactVerificationCode(StrEnum):
    NOT_SEALED = "not_sealed"
    NOT_HELD = "not_held"
    UNSUPPORTED_FORMAT = "unsupported_format"
    MISSING_CONTENT = "missing_content"
    CORRUPT_CONTENT = "corrupt_content"


class ArtifactVerificationFailure(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="always")
    ref: ArtifactRef
    holder: ArtifactHolderRef
    code: ArtifactVerificationCode
