"""Execution faults for required clock state and assigned append targets."""

from enum import StrEnum
from typing import Self

from pydantic import model_validator

from app.dataModel.time.changes.section import PrepareTimeAdvanceSection
from app.dataModel.time.reads.capture import validate_publication_point
from app.dataModel.time.values.point import TimePoint, TimeRecord
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef


class TimeCommitIssueCode(StrEnum):
    OPERATION_MISMATCH = "time.commit.operation_mismatch"
    PUBLICATION_MISMATCH = "time.commit.publication_mismatch"
    TIMELINE_MISMATCH = "time.commit.timeline_mismatch"
    STATE_MISMATCH = "time.commit.state_mismatch"


class TimeCommitRelationIssue(TimeRecord):
    code: TimeCommitIssueCode
    request: PrepareTimeAdvanceSection
    observed: TimePoint | None

    @model_validator(mode="after")
    def operands(self) -> Self:
        request, proposal = self.request, self.request.proposal
        if self.code is TimeCommitIssueCode.STATE_MISMATCH:
            if self.observed is None or self.observed == proposal.base.point:
                raise ValueError("state mismatch requires a different observed point")
            if proposal.base.publication != request.expected_world:
                raise ValueError("state comparison requires the exact expected publication")
            validate_publication_point(request.expected_world, proposal.base.point)
            validate_publication_point(request.expected_world, self.observed)
        else:
            if self.observed is not None:
                raise ValueError("only state mismatch carries an observed point")
            matches = {
                TimeCommitIssueCode.OPERATION_MISMATCH: proposal.operation_id == request.operation_id,
                TimeCommitIssueCode.PUBLICATION_MISMATCH: proposal.base.publication == request.expected_world,
                TimeCommitIssueCode.TIMELINE_MISMATCH: proposal.base.point.timeline_id == request.expected_world.active_timeline_id,
            }
            if matches[self.code]:
                raise ValueError("mismatch requires different operands")
        return self


class TimeCommitFaultCode(StrEnum):
    REQUIRED_STATE_MISSING = "time.commit.required_state_missing"
    STORED_STATE_CORRUPT = "time.commit.stored_state_corrupt"
    SOURCE_BINDING_MISMATCH = "time.commit.source_binding_mismatch"
    UNSUPPORTED_STATE_VERSION = "time.commit.unsupported_state_version"
    TARGET_COLLISION = "time.commit.target_collision"
    APPEND_PROVENANCE_MISMATCH = "time.commit.append_provenance_mismatch"


class TimeCommitFault(TimeRecord):
    code: TimeCommitFaultCode
    publication: WorldPublicationRef
    state_ref: SectionStateRef | None
    target: WorldSnapshotRef | None

    @model_validator(mode="after")
    def target_context(self) -> Self:
        append = self.code in (TimeCommitFaultCode.TARGET_COLLISION,
                               TimeCommitFaultCode.APPEND_PROVENANCE_MISMATCH)
        if append:
            if self.target is None or self.state_ref is None or self.state_ref.snapshot != self.target:
                raise ValueError("append fault requires the assigned state and snapshot")
        elif self.target is not None:
            raise ValueError("read fault cannot carry an append target")
        return self
