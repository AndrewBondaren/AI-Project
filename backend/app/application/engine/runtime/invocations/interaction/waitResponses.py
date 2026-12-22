"""Present pending waits and deliver an accepted answer to its invocation."""

from pydantic import BaseModel

from app.application.engine.contracts.invocation.inputWait import InputReceived, PendingInput, Waiting
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.invocations.interaction import waitAdmission, waitCodec
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationStatus


def event(graph: InvocationGraph, plan: ExecutionPlan, record: InvocationRecord) -> InputReceived[BaseModel] | None:
    wait = graph.accepted_wait(record)
    if wait is None or wait.accepted is None:
        return None
    contract = waitAdmission.declared_contract(graph, plan, wait)
    return InputReceived(contract, waitCodec.decode(wait.accepted.payload, contract.input_type))


def waiting(graph: InvocationGraph, plan: ExecutionPlan) -> Waiting[BaseModel]:
    return Waiting(tuple(PendingInput(w.wait_id, w.binding.revision,
                         waitCodec.decode(w.intermediate, waitAdmission.declared_contract(graph, plan, w).intermediate_type))
                         for w in graph.waits.values() if w.accepted is None and
                         graph.records[w.invocation_id].status == InvocationStatus.WAITING_INPUT))
