from typing import assert_type
from app.application.time.storage.statePort import ITimeAcceptedStateReader, ITimeCommitBinding, IBoundTimeStateWriter
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.storage.append import TimeAppendConflict, TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.read import TimeAcceptedStateRead


async def read_clock(reader: ITimeAcceptedStateReader, request: TimeAcceptedStateRead, scope: CommitReadScope) -> None:
    assert_type(await reader.read(request, scope), TimeCapture)


async def append_clock(binding: ITimeCommitBinding, request: TimeStateAppend, scope: CommitScope) -> None:
    writer = binding.bind(scope)
    assert_type(writer, IBoundTimeStateWriter)
    assert_type(await writer.append(request), TimeStateAppended | TimeAppendConflict)
