"""Clock inserts in borrowed scope; docs/tz_time.md#граница-writer-и-storage."""

from app.application.time.encoding.historyCodec import TimeHistoryCodec
from app.application.time.integration.errors import TimeCommitInfrastructureError
from app.application.time.storage.historyErrors import TimeHistoryInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitScope
from app.dataModel.time.results.commit import TimeCommitFault, TimeCommitFaultCode
from app.dataModel.time.results.history import TimeHistoryFault, TimeHistoryFaultCode
from app.dataModel.time.storage.append import TIME_ADVANCE_HISTORY_FORMAT, TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.state import CLOCK_FORMAT, CLOCK_SECTION, StoredTimeState, TimeClockState
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from app.db.models.timeStates import TimeSnapshotRow
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.encoding.canonicalCodec import CanonicalEncodingError, content_digest


class SqliteTimeStateStore:
    def __init__(self, access: ScopedSqliteAccess, codec: TimeHistoryCodec) -> None:
        self._access, self._codec = access, codec

    async def append(self, request: TimeStateAppend, scope: CommitScope) -> TimeStateAppended:
        scope.assert_active()
        request = TimeStateAppend.model_validate(request, strict=True)
        state_ref = SectionStateRef(snapshot=request.snapshot, section_key=CLOCK_SECTION, format_version=CLOCK_FORMAT)
        history_ref = SectionHistoryRef(snapshot=request.snapshot, section_key=CLOCK_SECTION,
            format_version=TIME_ADVANCE_HISTORY_FORMAT)
        if self._access.registry.operation_id(scope) != request.operation_id:
            raise TimeCommitInfrastructureError((TimeCommitFault(code=TimeCommitFaultCode.APPEND_PROVENANCE_MISMATCH,
                publication=request.patch.proposal.base.publication, state_ref=state_ref, target=request.snapshot),))
        target = request.snapshot.snapshot_id
        state = await self._access.one_row(scope, TimeSnapshotRow,
            "SELECT * FROM time_snapshot_states WHERE snapshot_id=?", (target,))
        history_exists = await self._access.one(scope,
            "SELECT 1 FROM time_snapshot_history WHERE snapshot_id=?", (target,)) is not None
        if state is not None or history_exists:
            raise TimeCommitInfrastructureError((TimeCommitFault(code=TimeCommitFaultCode.TARGET_COLLISION,
                publication=request.patch.proposal.base.publication, state_ref=state_ref, target=request.snapshot),))
        try:
            payload = self._codec.encode(request.patch)
        except CanonicalEncodingError as error:
            raise TimeHistoryInfrastructureError((TimeHistoryFault(code=TimeHistoryFaultCode.HISTORY_DECODE_REJECTED,
                history_ref=history_ref, expected_operation_id=request.operation_id),)) from error
        stored = StoredTimeState(ref=state_ref, state=TimeClockState(point=request.patch.proposal.interval.end))
        await self._access.insert(scope, TimeSnapshotRow(target, stored.model_dump_json()))
        await self._access.insert(scope, TimeSnapshotHistoryRow(target, request.snapshot.world_uid,
            request.operation_id, TIME_ADVANCE_HISTORY_FORMAT, payload, content_digest(payload).hex()))
        scope.assert_active()
        return TimeStateAppended(state_ref=state_ref, history_ref=history_ref)
