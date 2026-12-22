"""Apply admitted interaction transitions to an in-memory invocation graph."""

from app.dataModel.engine.dag.invocations.inputWait import AcceptedInput, SavedWait
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationStatus


def suspend(graph: InvocationGraph) -> None:
    graph.waiting_for_input = True


def unblock(graph: InvocationGraph) -> None:
    graph.waiting_for_input = False


def open_wait(graph: InvocationGraph, record: InvocationRecord, wait: SavedWait) -> None:
    graph.waits[wait.wait_id] = wait
    record.status = InvocationStatus.WAITING_INPUT


def consume(graph: InvocationGraph, wait: SavedWait, accepted: AcceptedInput) -> None:
    record = graph.records[wait.invocation_id]
    graph.waits[wait.wait_id] = wait.model_copy(update={"accepted": accepted})
    unblock(graph)
    record.step_index += 1
    record.step_attempts = 0
    record.status = InvocationStatus.READY


def cancel_wait(graph: InvocationGraph, child: InvocationRecord) -> None:
    if not graph.owns(child) or child.caller_invocation_id is None or child.status != InvocationStatus.WAITING_INPUT:
        raise ValueError("cancellation requires a child waiting for input")
    caller = graph.records[child.caller_invocation_id]
    child.status = InvocationStatus.CANCELLED
    if graph.join_complete(caller):
        unblock(graph)


def cancel_execution(graph: InvocationGraph) -> bool:
    if graph.response is not None or graph.failure is not None or graph.cancellation is not None:
        return False
    for record in graph.records.values():
        if not record.status.is_terminal:
            record.status = InvocationStatus.CANCELLED
    unblock(graph)
    graph.cancellation = "execution cancelled"
    return True
