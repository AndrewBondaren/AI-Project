# pyright: strict
"""Immutable, step-local diagnostics for the existing node validation reports."""

from dataclasses import dataclass
from enum import Enum

from pydantic import BaseModel

from app.application.engine.contracts.invocation.callTarget import TargetSignature
from app.application.engine.contracts.invocation.nodeStep import CallGroup, Dispatch, RequestIndex, SuspendedCall, validate_requests
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.validation.nodeValidationError import NodeErrorSeverity
from app.application.engine.validation.validationStatus import ValidationResult, ValidationStatus
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class StepCheck(Enum):
    REQUEST = "request"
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
    *, request_index: RequestIndex | None = None, exact: bool = True,
) -> T | None:
    if exact and type(value) is not expected:
        errors.add(TransactionStepIssue(check, ValidationStatus.FAIL, "schema_mismatch",
                                        f"expected exact class {expected.__name__}, got {type(value).__name__}",
                                        NodeErrorSeverity.FAIL, request_index=request_index))
        return None
    admitted, report = validator.validate(value, expected)
    collect_report(errors, check, report, request_index)
    return admitted


def admit_call(outcome: SuspendedCall[BaseModel] | CallGroup[BaseModel], state_type: type[BaseModel],
               targets: tuple[TargetSignature, ...], *, protected: bool) -> tuple[BaseModel, tuple[Dispatch, ...]]:
    errors = ValidatorAggregationHelper((TransactionStepIssue,))

    def key_failure(index: RequestIndex | None, code: str, message: str) -> None:
        errors.add(TransactionStepIssue(StepCheck.KEY, ValidationStatus.FAIL, code, message,
                                        NodeErrorSeverity.FAIL, request_index=index))

    def malformed(index: RequestIndex | None, message: str) -> None:
        errors.add(TransactionStepIssue(StepCheck.REQUEST, ValidationStatus.FAIL, "invalid_request", message,
                                        NodeErrorSeverity.FAIL, request_index=index))

    try:
        requests = outcome.requests if isinstance(outcome, CallGroup) else (outcome,)
    except AttributeError:
        malformed(None, "missing CALL requests")
        indexed = ()
    else:
        indexed = validate_requests(requests, report=key_failure, malformed=malformed)
    invalid_keys = any(issue.check is StepCheck.KEY for issue in errors.snapshot())
    validator = ContractValidator()
    try:
        state = outcome.state
    except AttributeError:
        state = None
        errors.add(TransactionStepIssue(StepCheck.STATE, ValidationStatus.FAIL, "missing", "missing CALL state",
                                        NodeErrorSeverity.FAIL))
    else:
        check_step_value(errors, validator, StepCheck.STATE, state, state_type, exact=protected)
    admitted: list[Dispatch] = []
    for index, key, request in indexed:
        try:
            candidate = request.target
            target = next((target for target in targets if target.matches(candidate)), None)
        except AttributeError:
            malformed(index, "incomplete CALL target")
            continue
        if target is None:
            errors.add(TransactionStepIssue(StepCheck.TARGET, ValidationStatus.FAIL, "undeclared_target",
                                            "undeclared CALL target", NodeErrorSeverity.FAIL,
                                            request_index=index))
            continue
        try:
            value = request.input
        except AttributeError:
            malformed(index, "missing CALL input")
            continue
        checked = check_step_value(errors, validator, StepCheck.INPUT, value, target.input_type,
                                   request_index=index, exact=protected)
        if key is not None and checked is not None:
            admitted.append(Dispatch(key, target, checked))
    errors.raise_if_any(ValueError if invalid_keys else TypeError)
    assert state is not None
    return state, tuple(admitted)
