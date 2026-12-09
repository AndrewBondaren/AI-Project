"""Clock history row; docs/tz_time.md#representation-и-диагностика-history."""

from pydantic import ConfigDict
from pydantic.dataclasses import dataclass

from app.dataModel.identity.uid import EntityUid
from app.dataModel.patch.values import FormatVersion
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex


@dataclass(frozen=True, config=ConfigDict(strict=True, extra="forbid", revalidate_instances="always"))
class TimeSnapshotHistoryRow:
    __table__ = "time_snapshot_history"
    __pk__ = "snapshot_id"
    snapshot_id: EntityUid
    world_uid: EntityUid
    operation_id: EntityUid
    format_version: FormatVersion
    payload: bytes
    checksum: RevisionHex
