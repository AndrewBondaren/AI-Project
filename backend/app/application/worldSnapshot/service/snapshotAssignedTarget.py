"""Attempt-local assigned identities and already checked parent metadata."""
from collections.abc import Mapping
from dataclasses import dataclass
from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, SnapshotRef, WorldSnapshotRef
from app.dataModel.worldSnapshot.metadata.envelope import CreatedAtUtc, SnapshotEnvelope


@dataclass(frozen=True)
class SnapshotAssignedTarget:
    world_snapshot: WorldSnapshotRef
    player_snapshots: tuple[PlayerSnapshotRef, ...]
    created_at: CreatedAtUtc
    bases: Mapping[SnapshotRef, SnapshotEnvelope]
