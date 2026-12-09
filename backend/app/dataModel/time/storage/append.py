"""Assigned append input and transaction-local acknowledgements.

Contract: docs/tz_time.md#граница-writer-и-storage.
"""

from typing import Self

from pydantic import model_validator

from app.dataModel.identity.uid import EntityUid
from app.dataModel.time.changes.section import TimeAdvancePatch
from app.dataModel.time.values.point import TimePoint, TimeRecord
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceBinding
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef

TIME_ADVANCE_HISTORY_FORMAT = 1


class TimeStateAppend(TimeRecord):
    operation_id: EntityUid
    snapshot: WorldSnapshotRef
    patch: TimeAdvancePatch
    next_publication: WorldPublicationRef
    source: SectionSourceBinding

    @model_validator(mode="after")
    def assigned_target(self) -> Self:
        proposal, target = self.patch.proposal, self.next_publication
        end = proposal.interval.end
        if self.operation_id != proposal.operation_id or self.operation_id != self.patch.header.ref.operation_id:
            raise ValueError("append operation must match the original patch")
        if self.snapshot.world_uid != end.world_uid or self.snapshot.timeline_id != end.timeline_id:
            raise ValueError("assigned snapshot must match the advanced point scope")
        if (not target.gameplay_started or target.snapshot_head != self.snapshot
                or target.world_uid != self.snapshot.world_uid
                or target.active_timeline_id != self.snapshot.timeline_id):
            raise ValueError("next publication must address the assigned snapshot")
        return self


class TimeStateAppended(TimeRecord):
    state_ref: SectionStateRef
    history_ref: SectionHistoryRef


class TimeAppendConflict(TimeRecord):
    expected: TimePoint
    observed: TimePoint
