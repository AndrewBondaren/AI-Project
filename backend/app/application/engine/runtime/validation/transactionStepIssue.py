# pyright: strict
"""Immutable, step-local diagnostics for the existing node validation reports."""

from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel

from app.application.engine.contracts.invocation.callTarget import TargetSignature
from app.application.engine.contracts.invocation.nodeStep import Dispatch, RequestIndex, validate_requests
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.validation.nodeValidationError import NodeErrorSeverity
from app.application.engine.validation.validationStatus import ValidationResult, ValidationStatus
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class StepCheck(Enum):
    KEY = "key"
    TARGET = "target"
    STATE = "state"
    INPUT = "input"
    OUTPUT = "output"
    SEMANTIC = "semantic"


@dataclass(frozen=True)
class TransactionStepIssue:
    check: StepCheck
    status: ValidationStatus
    code: str
    message: str
    severity: NodeErrorSeverity
    field: str | None = None
    request_index: RequestIndex | None = None


def collect_report(errors: ValidatorAggregationHelper[TransactionStepIssue], check: StepCheck,
                   report: ValidationResult, request_index: RequestIndex | None = None) -> None:
    if report.ok:
        return
    if not report.errors:
        errors.add(TransactionStepIssue(check, report.status, report.status.value,
                                        "validation failed without details", NodeErrorSeverity.FAIL,
                                        request_index=request_index))
    for issue in report.errors:
        errors.add(TransactionStepIssue(check, report.status, issue.code, issue.message, issue.severity,
                                        issue.field, request_index))


def check_step_value[T: BaseModel](
    errors: ValidatorAggregationHelper[TransactionStepIssue], validator: ContractValidator,
    check: StepCheck, value: object, expected: type[T],
    *, request_index: RequestIndex | None = None,
) -> T | None:
    if type(value) is not expected:
        errors.add(TransactionStepIssue(check, ValidationStatus.FAIL, "schema_mismatch",
                                        f"expected exact class {expected.__name__}, got {type(value).__name__}",
                                        NodeErrorSeverity.FAIL, request_index=request_index))
        return None
    admitted, report = validator.validate(value, expected)
    collect_report(errors, check, report, request_index)
    return admitted


def admit_call(state: BaseModel, state_type: type[BaseModel], requests: tuple[Dispatch, ...],
               targets: tuple[TargetSignature, ...], *, protected: bool) -> None:
    errors = ValidatorAggregationHelper((TransactionStepIssue,))

    def key_failure(index: RequestIndex | None, code: str, message: str) -> None:
        errors.add(TransactionStepIssue(StepCheck.KEY, ValidationStatus.FAIL, code, message,
                                        NodeErrorSeverity.FAIL, request_index=index))

    validate_requests(requests, report=key_failure)
    invalid_keys = bool(errors.snapshot())
    validator = ContractValidator() if protected else None
    if validator is not None:
        check_step_value(errors, validator, StepCheck.STATE, state, state_type)
    for index, request in enumerate(requests):
        target = next((target for target in targets if target == request.target), None)
        if target is None:
            errors.add(TransactionStepIssue(StepCheck.TARGET, ValidationStatus.FAIL, "undeclared_target",
                                            "undeclared CALL target", NodeErrorSeverity.FAIL,
                                            request_index=RequestIndex(index)))
        elif validator is not None:
            check_step_value(errors, validator, StepCheck.INPUT, request.input, target.input_type,
                             request_index=RequestIndex(index))
    errors.raise_if_any(ValueError if invalid_keys else TypeError)
