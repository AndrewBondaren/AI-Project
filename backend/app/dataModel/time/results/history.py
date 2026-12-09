"""History representation diagnostics; docs/tz_time.md#representation-и-диагностика-history."""

from enum import StrEnum

from app.dataModel.identity.uid import EntityUid
from app.dataModel.time.values.point import TimeRecord
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef


class TimeHistoryFaultCode(StrEnum):
    HISTORY_DECODE_REJECTED = "time.history.decode_rejected"


class TimeHistoryFault(TimeRecord):
    code: TimeHistoryFaultCode
    history_ref: SectionHistoryRef
    expected_operation_id: EntityUid
