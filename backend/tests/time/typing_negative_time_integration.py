from app.application.time.storage.statePort import ITimeAcceptedStateReader, IBoundTimeStateWriter
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.dataModel.time.changes.advance import TimeAdvanceProposal
from app.dataModel.time.reads.request import CurrentTimeRead
from app.dataModel.time.storage.append import TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.read import TimeAcceptedStateRead


async def invalid(reader: ITimeAcceptedStateReader, writer: IBoundTimeStateWriter,
                  query: CurrentTimeRead, proposal: TimeAdvanceProposal,
                  request: TimeAcceptedStateRead, append: TimeStateAppend, scope: CommitReadScope) -> None:
    await reader.read(query, scope)  # EXPECT: reportArgumentType
    await writer.append(proposal)  # EXPECT: reportArgumentType
    receipt: TimeStateAppended = await reader.read(request, scope)  # EXPECT: reportAssignmentType
    result: TimeStateAppended = await writer.append(append)  # EXPECT: reportAssignmentType
