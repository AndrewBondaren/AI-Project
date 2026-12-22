"""Check the persisted wait set without altering the graph."""

from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.workflow.scheduling.barrier import current
from app.application.engine.runtime.invocations.interaction.waitAdmission import declared_contract
from app.application.engine.runtime.invocations.interaction.waitCodec import decode
from app.dataModel.engine.dag.identity import InvocationId, Ordinal
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationStatus


type WaitStep = tuple[InvocationId, Ordinal]


def completed_join(graph: InvocationGraph, plan: ExecutionPlan) -> bool:
    """Return whether cancellation has unblocked a waiting caller."""
    unblocked = False
    pending: set[InvocationId] = set()
    requests: set[str] = set()
    steps: set[WaitStep] = set()
    for key, wait in graph.waits.items():
        record = graph.records[wait.invocation_id]
        step = (wait.invocation_id, wait.step_index)
        if key != wait.wait_id or wait.binding.owner != graph.interaction_owner or step in steps:
            raise ValueError("invalid persisted wait binding")
        steps.add(step)
        contract = declared_contract(graph, plan, wait)
        decode(wait.intermediate, contract.intermediate_type)
        if wait.accepted is not None:
            receipt = wait.accepted.receipt
            if (receipt.wait_id != key or receipt.request_id in requests or receipt.revision != wait.binding.revision + 1
                    or wait.step_index >= record.step_index):
                raise ValueError("invalid persisted input receipt")
            requests.add(receipt.request_id)
            if (record.step_index == wait.step_index + 1
                    and record.status in (InvocationStatus.READY, InvocationStatus.RUNNING)
                    and record.continuation is None):
                raise ValueError("accepted input has no continuation")
            decode(wait.accepted.payload, contract.input_type)
        elif record.status != InvocationStatus.CANCELLED or graph.cancellation is None:
            if wait.step_index != record.step_index or record.continuation is None:
                raise ValueError("invalid pending continuation")
            if record.status == InvocationStatus.CANCELLED and record.caller_invocation_id is not None:
                caller = graph.records[record.caller_invocation_id]
                if record.caller_step == caller.step_index and graph.join_complete(caller):
                    unblocked = True
            else:
                pending.add(record.invocation_id)
    if pending != {r.invocation_id for r in graph.records.values() if r.status == InvocationStatus.WAITING_INPUT}:
        raise ValueError("input wait differs from invocation state")
    if graph.waiting_for_input and not unblocked:
        barrier = current(graph, plan)
        if not pending or any(r.status == InvocationStatus.RUNNING or (graph.runnable(r) and barrier.admits(graph, r))
                              for r in graph.records.values()):
            raise ValueError("invalid waiting execution")
    return unblocked
