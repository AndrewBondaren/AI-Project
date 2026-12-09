from app.application.time.storage.statePort import ITimeAcceptedStateReader, IBoundTimeStateWriter
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.dataModel.time.changes.advance import TimeAdvanceProposal
from app.dataModel.time.reads.request import CurrentTimeRead
from app.dataModel.time.storage.append import TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.application.time.storage.statePort import ITimeStateStore
from app.db.models.time.historyRows import TimeSnapshotHistoryRow


async def invalid(reader: ITimeAcceptedStateReader, writer: IBoundTimeStateWriter,
                  query: CurrentTimeRead, proposal: TimeAdvanceProposal,
                  request: TimeAcceptedStateRead, append: TimeStateAppend, scope: CommitReadScope) -> None:
    await reader.read(query, scope)  # EXPECT: reportArgumentType
    await writer.append(proposal)  # EXPECT: reportArgumentType
    receipt: TimeStateAppended = await reader.read(request, scope)  # EXPECT: reportAssignmentType
    result: TimeStateAppended = await writer.append(append)  # EXPECT: reportAssignmentType


async def wrong_store_scope(store: ITimeStateStore, request: TimeStateAppend, scope: CommitReadScope) -> None:
    await store.append(request, scope)  # EXPECT: reportArgumentType


def invalid_history_row() -> None:
    TimeSnapshotHistoryRow(123, "world", "op", 1, b"payload", "a" * 64)  # EXPECT: reportArgumentType
    TimeSnapshotHistoryRow("snapshot", "world", "op", 1, "payload", "a" * 64)  # EXPECT: reportArgumentType
