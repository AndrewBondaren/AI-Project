# pyright: strict
"""Immutable, step-local diagnostics for the existing node validation reports."""

from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel

from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.validation.nodeValidationError import NodeErrorSeverity
from app.application.engine.validation.validationStatus import ValidationResult, ValidationStatus
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class StepCheck(Enum):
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


def collect_report(errors: ValidatorAggregationHelper[TransactionStepIssue], check: StepCheck,
                   report: ValidationResult) -> None:
    if report.ok:
        return
    if not report.errors:
        errors.add(TransactionStepIssue(check, report.status, report.status.value,
                                        "validation failed without details", NodeErrorSeverity.FAIL))
    for issue in report.errors:
        errors.add(TransactionStepIssue(check, report.status, issue.code, issue.message, issue.severity, issue.field))


def check_step_value[T: BaseModel](
    errors: ValidatorAggregationHelper[TransactionStepIssue], validator: ContractValidator,
    check: StepCheck, value: object, expected: type[T],
) -> T | None:
    if type(value) is not expected:
        errors.add(TransactionStepIssue(check, ValidationStatus.FAIL, "schema_mismatch",
                                        f"expected exact class {expected.__name__}, got {type(value).__name__}",
                                        NodeErrorSeverity.FAIL))
        return None
    admitted, report = validator.validate(value, expected)
    collect_report(errors, check, report)
    return admitted
