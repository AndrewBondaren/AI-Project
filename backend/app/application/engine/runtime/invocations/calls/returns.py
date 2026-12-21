"""Join completed calls and deliver their checked outcomes to the caller."""

from collections.abc import Callable
from time import time
from typing import TYPE_CHECKING

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.resumeEvent import (
    CallCancelled, CallFailure, CallResults, CallRuntimeFailure, CallSuccess, ReturnedCall,
)
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues, error_variant
from app.dataModel.engine.dag.diagnostics import ExecutionDiagnostic, ExecutionEventCode, ExecutionSeverity
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status
from app.dataModel.engine.dag.nodeStatus import NodeStatus

if TYPE_CHECKING:
    from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator


def complete_without_payload(record: InvocationRecord, status: Status, protected: ProtectedValues | None) -> None:
    if protected is not None:
        protected.record_empty_return(record, status)
    record.status = status


def ready(owner: "InvocationCoordinator", advance: Callable[[InvocationRecord], None]) -> tuple[InvocationRecord, ...]:
    graph = owner.graph
    if owner.protected is not None:
        owner.protected.check_graph(graph)
    records = graph.records
    changed = True
    while changed:
        changed = False
        for record in records.values():
            if graph.join_complete(record):
                changed = True
                advance(record)
            if record.status != Status.READY:
                continue
            failed = next((records[key] for key in record.dependency_bindings
                           if records[key].status in (Status.FAILED, Status.CANCELLED)), None)
            if failed is None:
                continue
            changed = True
            node = owner.plan.nodes[record.node_id].node
            if not isinstance(node, (PythonNode, ResumablePythonNode)):
                raise TypeError("unsupported invocation binding")
            record.attempt_counter = max(record.attempt_counter, 1)
            record.diagnostics += (ExecutionDiagnostic(
                identity=record.identity(), phase=node.phase, pass_number=graph.pass_number,
                level=0, timestamp=time(), code=ExecutionEventCode.NODE_FINISHED,
                severity=ExecutionSeverity.ERROR, status=NodeStatus.FAILED,
                message=f"prerequisite {failed.invocation_id} ended with {failed.status}",
            ),)
            complete_without_payload(record, Status.FAILED, owner.protected)
    return tuple(r for r in records.values() if r.status == Status.READY and
                 all(records[k].status == Status.SUCCEEDED for k in r.dependency_bindings))


def event(owner: "InvocationCoordinator", parent: InvocationRecord) -> CallResults:
    protected = owner.protected
    step = protected.return_step(owner.graph, parent) if protected is not None else parent.step_index - 1
    children = owner.children(parent, step)
    if protected is not None and (not children or any(not child.status.is_terminal for child in children)):
        raise RestoreFailure("protected resume requires a complete CALL group")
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
