from typing import assert_type
from app.application.time.storage.statePort import ITimeAcceptedStateReader, ITimeCommitBinding, IBoundTimeStateWriter
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.storage.append import TimeAppendConflict, TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.application.time.storage.commitBinding import TimeCommitBinding
from app.application.time.storage.statePort import ITimeStateStore
from app.db.repositories.sqlite.time.stateStore import SqliteTimeStateStore
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from app.dataModel.identity.uid import EntityUid
from app.dataModel.patch.values import FormatVersion
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex


async def read_clock(reader: ITimeAcceptedStateReader, request: TimeAcceptedStateRead, scope: CommitReadScope) -> None:
    assert_type(await reader.read(request, scope), TimeCapture)


async def append_clock(binding: ITimeCommitBinding, request: TimeStateAppend, scope: CommitScope) -> None:
    writer = binding.bind(scope)
    assert_type(writer, IBoundTimeStateWriter)
    assert_type(await writer.append(request), TimeStateAppended | TimeAppendConflict)


def concrete_binding(reader: ITimeAcceptedStateReader, store: SqliteTimeStateStore) -> ITimeCommitBinding:
    port: ITimeStateStore = store
    return TimeCommitBinding(reader, port)


def history_row_types(row: TimeSnapshotHistoryRow) -> None:
    assert_type(row.snapshot_id, EntityUid)
    assert_type(row.world_uid, EntityUid)
    assert_type(row.operation_id, EntityUid)
    assert_type(row.format_version, FormatVersion)
    assert_type(row.payload, bytes)
    assert_type(row.checksum, RevisionHex)
