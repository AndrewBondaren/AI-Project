"""Immutable SQL rows for Snapshot core; no publication behavior or IO."""

from dataclasses import dataclass, field
from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind


def require_holder_event_kind(value: ArtifactHolderEventKind) -> None:
    if type(value) is not ArtifactHolderEventKind:
        raise TypeError("holder event kind must be ArtifactHolderEventKind")


def _decode_event_kind(value: str) -> ArtifactHolderEventKind:
    if type(value) is not str:
        raise TypeError("persisted holder event kind must be SQL TEXT")
    return ArtifactHolderEventKind(value)


def _encode_event_kind(value: ArtifactHolderEventKind) -> str:
    require_holder_event_kind(value)
    return value.value



@dataclass(frozen=True)
class ArtifactHolderEventRow:
    __table__ = "artifact_holder_events"
    __pk__ = "event_id"

    event_id: str
    artifact_id: str
    holder_kind: str
    operation_id: str | None
    fence: int | None
    retained_artifact_id: str | None
    world_snapshot_id: str | None
    player_snapshot_id: str | None
    predecessor_id: str | None
    event_seq: int
    event_kind: ArtifactHolderEventKind = field(metadata={"from_db": _decode_event_kind, "to_db": _encode_event_kind})
    pin_id: str | None = None

    def __post_init__(self) -> None:
        require_holder_event_kind(self.event_kind)
