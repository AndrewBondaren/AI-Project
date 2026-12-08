"""Clock infrastructure failures do not become semantic refusals."""

from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.time.results.commit import TimeCommitFault, TimeCommitFaultCode
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection
from app.dataModel.time.results.refusal import TimeRefusalContractCode, TimeSectionRefused
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class TimeCommitInfrastructureError(PublicationInfrastructureError):
    def __init__(self, issues: tuple[TimeCommitFault, ...]) -> None:
        if type(issues) is not tuple or not issues:
            raise ValueError("clock infrastructure failure requires a nonempty tuple")
        errors = ValidatorAggregationHelper((TimeCommitFault,))
        for issue in issues:
            errors.add(issue)
        self.issues = errors.snapshot()
        super().__init__(self.issues)


class TimeStoredStateError(PublicationInfrastructureError):
    """Internal payload failure; the required reader supplies the exact query context."""

    def __init__(self, code: TimeCommitFaultCode) -> None:
        if code not in (TimeCommitFaultCode.STORED_STATE_CORRUPT, TimeCommitFaultCode.SOURCE_BINDING_MISMATCH):
            raise ValueError("unexpected payload failure code")
        self.code = code
        super().__init__(code)


class TimeRefusalContractError(PublicationInfrastructureError):
    def __init__(self, refusal: TimeSectionRefused, expected_request: PrepareTimeAdvanceSection,
                 violations: tuple[TimeRefusalContractCode, ...]) -> None:
        if (type(violations) is not tuple or not violations
                or any(type(code) is not TimeRefusalContractCode for code in violations)
                or tuple(code for code in TimeRefusalContractCode if code in violations) != violations):
            raise ValueError("refusal violations must be nonempty, unique and ordered")
        self.refusal = TimeSectionRefused.model_validate(refusal, strict=True)
        self.expected_request = PrepareTimeAdvanceSection.model_validate(expected_request, strict=True)
        self.violations = violations
        super().__init__(refusal, expected_request, violations)
