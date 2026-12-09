"""Borrowed writer; contract: docs/tz_time.md#граница-writer-и-storage."""

from app.application.publication.errors import PublicationInfrastructureError
from app.application.time.storage.statePort import ITimeAcceptedStateReader, ITimeStateStore
from app.application.worldSnapshot.contracts.commitScope import CommitScope
from app.dataModel.time.storage.append import TimeAppendConflict, TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.read import TimeAcceptedStateRead


class BoundTimeStateWriter:
    def __init__(self, scope: CommitScope, reader: ITimeAcceptedStateReader, store: ITimeStateStore) -> None:
        self._scope, self._reader, self._store = scope, reader, store

    async def append(self, request: TimeStateAppend) -> TimeStateAppended | TimeAppendConflict:
        self._scope.assert_active()
        request = TimeStateAppend.model_validate(request, strict=True)
        base = request.patch.proposal.base
        observed = await self._reader.read(TimeAcceptedStateRead(publication=base.publication,
            source=request.source), self._scope.read_scope)
        if observed.publication != base.publication:
            raise PublicationInfrastructureError("Time reader returned another query publication")
        if observed.point != base.point:
            return TimeAppendConflict(expected=base.point, observed=observed.point)
        self._scope.assert_active()
        return await self._store.append(request, self._scope)


class TimeCommitBinding:
    def __init__(self, reader: ITimeAcceptedStateReader, store: ITimeStateStore) -> None:
        self._reader, self._store = reader, store

    def bind(self, scope: CommitScope) -> BoundTimeStateWriter:
        scope.assert_active()
        return BoundTimeStateWriter(scope, self._reader, self._store)
