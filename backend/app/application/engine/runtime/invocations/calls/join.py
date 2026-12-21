"""Validate the CALL barrier independently of value evidence."""

from collections.abc import Iterator
from dataclasses import dataclass

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationStatus as Status


def require_return(graph: InvocationGraph, caller: InvocationRecord, step: int) -> None:
    if not graph.group_complete(caller, step):
        raise RestoreFailure("resume requires a complete CALL group")


def check_joins(graph: InvocationGraph) -> None:
    for record in graph.records.values():
        if record.caller_invocation_id is not None and not record.status.is_terminal:
            parent = graph.records.get(record.caller_invocation_id)
            if (parent is None or parent.status != Status.WAITING_CALLS
                    or parent.step_index != record.caller_step):
                raise RestoreFailure("unfinished CALL outside its waiting group")
        if record.status == Status.WAITING_CALLS:
            if record.continuation is None or not graph.call_children(record, record.step_index):
                raise RestoreFailure("empty persisted join")
        elif record.continuation is not None and record.status in (Status.READY, Status.RUNNING):
            if graph.accepted_wait(record) is None:
                require_return(graph, record, record.step_index - 1)


@dataclass(frozen=True)
class FailedPrerequisite:
    consumer: InvocationRecord
    producer: InvocationRecord


def pending(graph: InvocationGraph) -> Iterator[InvocationRecord | FailedPrerequisite]:
    for record in graph.records.values():
        if graph.join_complete(record):
            yield record
        if record.status == Status.READY:
            for key in record.dependency_bindings:
                producer = graph.records[key]
                if producer.status in (Status.FAILED, Status.CANCELLED):
                    yield FailedPrerequisite(record, producer)
                    break


def runnable(graph: InvocationGraph) -> tuple[InvocationRecord, ...]:
    return tuple(record for record in graph.records.values() if record.status == Status.READY and
                 all(graph.records[key].status == Status.SUCCEEDED for key in record.dependency_bindings))
