"""Immutable stage execution facts; no authority or transaction behavior."""

from dataclasses import dataclass


@dataclass(frozen=True)
class StageBindingRow:
    __table__ = "artifact_stage_bindings"
    __pk__ = ("operation_id", "stage_id")

    operation_id: str
    stage_id: str
    world_uid: str
    operation_kind: str
    preparation_fingerprint: str
    operation_fence: int
    artifact_kind: str
    format_key: str
    format_version: int
    content_hash: str
    nbytes: int
    row_count: int | None


@dataclass(frozen=True)
class StageGenerationRow:
    __table__ = "artifact_stage_generations"
    __pk__ = ("operation_id", "stage_id", "generation")

    operation_id: str
    stage_id: str
    generation: int
    predecessor_generation: int | None


@dataclass(frozen=True)
class StageAcquisitionRow:
    __table__ = "artifact_stage_acquisitions"
    __pk__ = ("operation_id", "stage_id", "generation")

    operation_id: str
    stage_id: str
    generation: int
    claim_id: str


@dataclass(frozen=True)
class StageCompletionRow:
    __table__ = "artifact_stage_completions"
    __pk__ = ("operation_id", "stage_id")

    operation_id: str
    stage_id: str
    generation: int
    claim_id: str
    artifact_id: str


@dataclass(frozen=True)
class StageReleaseRow:
    __table__ = "artifact_stage_releases"
    __pk__ = ("operation_id", "stage_id", "generation")

    operation_id: str
    stage_id: str
    generation: int
    claim_id: str
