from pydantic import BaseModel

from app.application.engine.contracts.invocation.inputWait import (
    InputConflict, InputWaitContract, InteractionPort, ResumeInput, WaitSpec,
)
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.dataModel.engine.dag.invocations.inputWait import AcceptedInput, InputReceipt, SavedWait
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationStatus
from app.application.engine.runtime.invocations.interaction.waitCodec import decode, encode
from app.application.engine.runtime.invocations.valueProjection import project


def check_owner(graph: InvocationGraph, port: InteractionPort | None) -> InteractionPort:
    if port is None or graph.interaction_owner is None or port.owner != graph.interaction_owner:
        raise PermissionError("execution belongs to a different interaction")
    return port


def declared_contract(graph: InvocationGraph, plan: ExecutionPlan, wait: SavedWait) -> InputWaitContract[BaseModel, BaseModel]:
    record = graph.records[wait.invocation_id]
    contract = plan.registrations[record.node_id].contract.input_wait
    if contract is None or (contract.contract_id, contract.version) != (wait.contract_id, wait.version):
        raise ValueError("input wait contract changed")
    return contract


def prepare_wait(graph: InvocationGraph, record: InvocationRecord, spec: WaitSpec[BaseModel, BaseModel],
                 declared: InputWaitContract[BaseModel, BaseModel] | None, port: InteractionPort | None) -> SavedWait:
    trusted = check_owner(graph, port)
    if declared is None or spec.contract != declared or spec.wait_id in graph.waits:
        raise InputConflict("undeclared input contract or reused wait id")
    intermediate = encode(spec.intermediate, declared.intermediate_type)
    binding = trusted.bind(spec.binding_ref, record.identity(), record.step_index)
    if binding.owner != trusted.owner or binding.reference != spec.binding_ref:
        raise PermissionError("interaction binding does not match execution")
    if binding.revision != spec.expected_revision:
        raise InputConflict("interaction revision changed before wait")
    return SavedWait(
        wait_id=spec.wait_id, invocation_id=record.invocation_id, step_index=record.step_index,
        contract_id=declared.contract_id, version=declared.version, binding=binding, intermediate=intermediate,
    )


def prepare_input[U: BaseModel](graph: InvocationGraph, plan: ExecutionPlan, request: ResumeInput[U],
                                port: InteractionPort | None) -> InputReceipt | tuple[SavedWait, AcceptedInput]:
    trusted = check_owner(graph, port)
    wait = graph.waits.get(request.wait_id)
    if wait is None or graph.cancellation is not None or request.expected_revision != wait.binding.revision:
        raise InputConflict("unknown, cancelled or stale wait")
    expected = declared_contract(graph, plan, wait).input_type
    value = request.payload
    payload = encode(value, expected)
    if wait.accepted is not None:
        accepted = wait.accepted
        if accepted.receipt.request_id == request.request_id and accepted.payload == payload:
            return accepted.receipt
        raise InputConflict("wait already consumed")
    if any(w.accepted and w.accepted.receipt.request_id == request.request_id for w in graph.waits.values()):
        raise InputConflict("request id already used")
    record = graph.records[wait.invocation_id]
    if record.status != InvocationStatus.WAITING_INPUT or record.step_index != wait.step_index:
        raise InputConflict("input is out of order")
    trusted.authorize(wait.binding, value)
    if project(value, expected) != project(decode(payload, expected), expected):
        raise InputConflict("authorized input differs from the accepted payload")
    receipt = InputReceipt(wait_id=wait.wait_id, request_id=request.request_id, revision=wait.binding.revision + 1)
    return wait, AcceptedInput(payload=payload, receipt=receipt)
