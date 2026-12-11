"""Time explicit advance caller; time-domain.md, Time caller/DAG binding."""
from enum import StrEnum

from app.dataModel.time.changes.advance import PrepareAdvance, TimeAdvanceProposal
from app.dataModel.time.changes.section import TimeAdvanceSection
from app.dataModel.time.results.errors import TimeAdvanceMustBePositive, TimeRangeOverflow
from app.dataModel.time.results.section import TimeSectionContextMismatch
from app.dataModel.time.values.point import TimeRecord


class PrepareTimeAdvanceOutput(TimeRecord):
    value: TimeAdvanceProposal | TimeAdvanceMustBePositive | TimeRangeOverflow


class PrepareTimeChangesOutput(TimeRecord):
    value: TimeAdvanceSection | TimeSectionContextMismatch | TimeAdvanceMustBePositive | TimeRangeOverflow


class TimeAdvanceCallerPhase(StrEnum):
    ADVANCE = "advance"
    SECTION = "section"


class TimeAdvanceCallerState(TimeRecord):
    request: PrepareAdvance
    phase: TimeAdvanceCallerPhase
