"""Validate and translate RETURN outcomes without modifying invocation state."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import BaseModel

from app.application.engine.contracts.invocation.nodeStep import Complete
from app.application.engine.runtime.invocations.calls.slots import InvocationSlots
from app.application.engine.contracts.invocation.resumeEvent import (
    CallCancelled, CallFailure, CallResults, CallRuntimeFailure, CallSuccess, ReturnedCall,
)
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan, phase_of
from app.application.engine.runtime.invocations.calls.join import FailedPrerequisite, require_return
from app.application.engine.runtime.invocations.protectedValues import error_variant
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.invocations.valueProjection import project
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.diagnostics import ExecutionDiagnostic, ExecutionEventCode, ExecutionSeverity
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status
from app.dataModel.engine.dag.nodeStatus import NodeStatus

if TYPE_CHECKING:
    from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator


def prerequisite_diagnostic(plan: ExecutionPlan, failure: FailedPrerequisite, pass_number: int,
                            timestamp: float) -> ExecutionDiagnostic:
    record, failed = failure.consumer, failure.producer
    return ExecutionDiagnostic(
        identity=record.identity(), phase=phase_of(plan.nodes[record.node_id].node), pass_number=pass_number,
        level=plan.invocation_levels[record.node_id], timestamp=timestamp, code=ExecutionEventCode.NODE_FINISHED,
        severity=ExecutionSeverity.ERROR, status=NodeStatus.FAILED,
        message=f"prerequisite {failed.invocation_id} ended with {failed.status}",
    )


def declared_error(owner: "InvocationCoordinator", record: InvocationRecord,
                   error: NodeError) -> tuple[int, type[NodeError]] | None:
    contract = owner.plan.registrations[record.node_id].contract
    for index, error_type in enumerate(contract.error_types):
        if owner.protected is not None:
            if type(error) is not error_type:
                continue
            if contract.retry_policy is not None:
                project(error, error_type)
        elif not isinstance(error, error_type):
            continue
        return index, error_type
    if owner.protected is not None:
        raise ValueError("undeclared protected error variant")
    return None


@dataclass(frozen=True)
class PreparedReturn:
    status: Status
    value: BaseModel | None = None
    wire: str | None = None
    error_index: int | None = None


def prepare(owner: "InvocationCoordinator", slots: InvocationSlots, record: InvocationRecord,
            effect: StepEffect) -> PreparedReturn:
    contract = owner.plan.registrations[record.node_id].contract
    if isinstance(effect.step, Complete):
        output = effect.step.output
        wire = slots.write(record, Slot.TERMINAL, output, contract.output_type)
        return PreparedReturn(Status.SUCCEEDED, output, wire)
    error = effect.error
    if error is not None:
        variant = declared_error(owner, record, error)
        if variant is not None:
            if contract.retry_policy is not None and contract.retry_policy(error, record.step_attempts):
                return PreparedReturn(Status.READY)
            wire = slots.prepare_error(record, error, variant)
            return PreparedReturn(Status.FAILED, error, wire, variant[0])
    status = Status.CANCELLED if effect.cancelled else Status.FAILED
    if slots.protected is not None:
        slots.protected.record_empty_return(record, status)
    return PreparedReturn(status)


def verify_replay(owner: "InvocationCoordinator", record: InvocationRecord, effect: StepEffect) -> None:
    contract = owner.plan.registrations[record.node_id].contract
    if isinstance(effect.step, Complete) and record.status == Status.SUCCEEDED:
        if record.terminal == owner.encode_slot(record, Slot.TERMINAL, effect.step.output, contract.output_type):
            return
    if effect.cancelled and record.status == Status.CANCELLED:
        return
    if effect.error is not None and record.status == Status.FAILED and record.error_index is not None:
        expected = error_variant(contract.error_types, record.error_index)
        if (isinstance(effect.error, expected) and
                record.terminal == owner.encode_slot(record, Slot.TERMINAL, effect.error, expected)):
            return
    raise ValueError("conflicting or stale RETURN")


def event(owner: "InvocationCoordinator", parent: InvocationRecord) -> CallResults:
    owner.require_owned(parent)
    protected = owner.protected
    step = protected.return_step(owner.graph, parent) if protected is not None else parent.step_index - 1
    require_return(owner.graph, parent, step)
    children = owner.children(parent, step)
    entries: list[ReturnedCall] = []
    calls = owner.plan.registrations[parent.node_id].contract.calls
    for child in children:
        if child.call_key is None:
            raise ValueError("missing return address")
        target = next(t for t in calls if t.node_id == child.node_id)
        if child.status == Status.SUCCEEDED:
            result = CallSuccess(owner.payload(child, Slot.TERMINAL, target.output_type))
        elif child.status == Status.CANCELLED:
            result = CallCancelled()
        elif child.error_index is not None:
            error_type = error_variant(target.error_types, child.error_index)
            result = CallFailure(owner.payload(child, Slot.TERMINAL, error_type))
        else:
            result = CallRuntimeFailure(child.identity())
        entries.append(ReturnedCall(child.call_key, target, result))
    return CallResults(tuple(entries))
