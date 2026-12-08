"""Concrete Time refusal transport; cross-issue checks belong to the handler."""

from enum import StrEnum

from app.dataModel.patch.results.sectionResult import SectionRefused
from app.dataModel.time.results.commit import TimeCommitRelationIssue


class TimeRefusalContractCode(StrEnum):
    REQUEST_MISMATCH = "time.refusal.request_mismatch"
    DUPLICATE_CODE = "time.refusal.duplicate_code"
    ORDER_MISMATCH = "time.refusal.order_mismatch"
    CATEGORY_MISMATCH = "time.refusal.category_mismatch"


class TimeSectionRefused(SectionRefused[TimeCommitRelationIssue]):
    pass
