"""Check a generated refusal against the invocation without repairing it."""

from app.application.time.integration.errors import TimeRefusalContractError
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection
from app.dataModel.time.results.commit import TimeCommitIssueCode, TimeCommitRelationIssue
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.time.results.refusal import TimeRefusalContractCode as Code, TimeSectionRefused
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome


class TimeRefusalValidator:
    def validate(self, refusal: TimeSectionRefused, expected_request: PrepareTimeAdvanceSection) -> None:
        if type(refusal) is not TimeSectionRefused:
            raise TypeError("expected concrete TimeSectionRefused")
        admission = ValidatorAggregationHelper((TimeCommitRelationIssue,))
        for issue in refusal.diagnostics:
            admission.add(issue)
        TimeSectionRefused.model_validate(refusal, strict=True)
        PrepareTimeAdvanceSection.model_validate(expected_request, strict=True)
        violations: list[Code] = []
        codes = tuple(issue.code for issue in refusal.diagnostics)
        if any(issue.request != expected_request for issue in refusal.diagnostics):
            violations.append(Code.REQUEST_MISMATCH)
        if len(set(codes)) != len(codes):
            violations.append(Code.DUPLICATE_CODE)
        order = tuple(TimeCommitIssueCode)
        ranks = tuple(order.index(code) for code in codes)
        if ranks != tuple(sorted(ranks)):
            violations.append(Code.ORDER_MISMATCH)
        category = Outcome.REJECTED if TimeCommitIssueCode.OPERATION_MISMATCH in codes else Outcome.CONFLICT
        if refusal.category is not category:
            violations.append(Code.CATEGORY_MISMATCH)
        if violations:
            raise TimeRefusalContractError(refusal, expected_request, tuple(violations))
