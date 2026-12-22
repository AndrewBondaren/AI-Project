"""Validate the CALL barrier independently of value evidence."""

from collections.abc import Iterator
from dataclasses import dataclass

from app.application.engine.contracts.invocation.executionStore import RestoreFailure, require_call_bindings
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationStatus as Status


def require_return(graph: InvocationGraph, caller: InvocationRecord, step: int) -> None:
    require_call_bindings(graph)
    if graph.pending_call_step(caller) != step or not graph.group_complete(caller, step):
        raise RestoreFailure("resume requires a complete CALL group")


def check_joins(graph: InvocationGraph) -> None:
    require_call_bindings(graph)
    for record in graph.records.values():
        if (record.continuation is None) != (record.state_contract is None):
            raise RestoreFailure("incomplete continuation binding")
        if (record.status in (Status.READY, Status.RUNNING) and record.continuation is None
                and record.step_index and graph.call_children(record, record.step_index - 1)):
            raise RestoreFailure("missing continuation after CALL")
        if record.caller_invocation_id is not None and not record.status.is_terminal:
            parent = graph.records.get(record.caller_invocation_id)
            if (parent is None or parent.status != Status.WAITING_CALLS
                    or parent.step_index != record.caller_step):
                raise RestoreFailure("unfinished CALL outside its waiting group")
        if record.status == Status.WAITING_CALLS:
            if record.continuation is None or not graph.call_children(record, record.step_index):
                raise RestoreFailure("empty persisted join")
        elif record.continuation is not None and record.status in (Status.READY, Status.RUNNING):
            if graph.accepted_wait(record) is None and not graph.group_complete(record, record.step_index - 1):
                raise RestoreFailure("resume requires a complete CALL group")


@dataclass(frozen=True)
class FailedPrerequisite:
    consumer: InvocationRecord
    producer: InvocationRecord


def pending(graph: InvocationGraph) -> Iterator[InvocationRecord | FailedPrerequisite]:
    for record in graph.records.values():
        if graph.join_complete(record):
            yield record
        if record.status == Status.READY:
            blockers = tuple(graph.blockers(record))
            if blockers and all(item.status.is_terminal for item in blockers):
                yield FailedPrerequisite(record, blockers[0])


def runnable(graph: InvocationGraph) -> tuple[InvocationRecord, ...]:
    return tuple(record for record in graph.records.values() if graph.runnable(record))
