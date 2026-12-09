"""Time storage capabilities borrowed from the Snapshot attempt.

Contract: docs/tz_time.md#контракт-записи-clock-state-и-history.
"""

from typing import Protocol

from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.storage.append import TimeAppendConflict, TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.dataModel.time.storage.state import PublicationTimeState, StoredTimeState
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef


class TimePayloads(Protocol):
    async def read_binding(self, publication: WorldPublicationRef, scope: CommitReadScope) -> PublicationTimeState | None: ...
    async def read_section(self, ref: SectionStateRef, scope: CommitReadScope) -> StoredTimeState | None: ...


class ITimeAcceptedStateReader(Protocol):
    async def read(self, request: TimeAcceptedStateRead, scope: CommitReadScope) -> TimeCapture: ...


class IBoundTimeStateWriter(Protocol):
    async def append(self, request: TimeStateAppend) -> TimeStateAppended | TimeAppendConflict: ...


class ITimeCommitBinding(Protocol):
    def bind(self, scope: CommitScope) -> IBoundTimeStateWriter: ...


class ITimeStateStore(Protocol):
    async def append(self, request: TimeStateAppend, scope: CommitScope) -> TimeStateAppended: ...
