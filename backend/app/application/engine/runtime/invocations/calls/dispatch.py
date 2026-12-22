"""Prepare new CALL addresses and values, or verify an exact replay."""

from collections.abc import Iterator
from dataclasses import dataclass

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import CallGroup, Dispatch, SuspendedCall
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.invocations.calls.slots import InvocationSlots
from app.application.engine.runtime.validation.transactionStepIssue import admit_call
from app.dataModel.engine.dag.identity import (
    ContractId, ContractVersion, NodeId, PlanInstanceId, call_plan_instance, invocation_id,
)
from app.dataModel.engine.dag.invocations.callBinding import AcceptedCallGroup, CallMember, CallStep
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status


@dataclass(frozen=True)
class Allocation:
    plan: ExecutionPlan
    slots: InvocationSlots
    limit: int

    def allocate(self, node_id: NodeId, instance: PlanInstanceId) -> InvocationRecord:
        graph = self.slots.graph
        self.plan.require_standard(node_id)
        key = invocation_id(instance, node_id)
        if key in graph.records:
            existing = graph.records[key]
            if (existing.execution_id != graph.execution_id or existing.invocation_id != key
                    or existing.plan_instance_id != instance or existing.node_id != node_id):
                raise RestoreFailure("invocation record does not match the requested address")
            return existing
        deps = tuple(self.allocate(dep, instance).invocation_id for dep in self.plan.nodes[node_id].node.deps)
        graph.require_capacity(self.limit, additional=1)
        contract = self.plan.registrations[node_id].contract
        record = InvocationRecord(execution_id=graph.execution_id, invocation_id=key, node_id=node_id,
                                  plan_instance_id=instance, plan_revision=graph.revision, contract_id=contract.contract_id,
                                  version=contract.version, dependency_bindings=deps)
        graph.records[key] = record
        if self.slots.protected is not None:
            self.slots.protected.register(record, graph)
        return record

    def allocate_children(self, nodes: tuple[NodeId, ...]) -> Iterator[InvocationRecord]:
        records = self.slots.graph.records
        occupied = {record.plan_instance_id for record in records.values()}
        for node in nodes:
            instance = call_plan_instance(len(records))
            if instance in occupied:
                raise RestoreFailure("CALL instance already exists")
            occupied.add(instance)
            yield self.allocate(node, instance)


def _bind_child(slots: InvocationSlots, parent: InvocationRecord, child: InvocationRecord,
                request: Dispatch) -> tuple[InvocationRecord, BaseModel]:
    child.caller_invocation_id = parent.invocation_id
    child.caller_step = parent.step_index
    child.call_key = request.key
    child.input = slots.write(child, Slot.INPUT, request.input, request.target.input_type, caller=parent)
    return child, request.input


@dataclass(frozen=True)
class PreparedCall:
    binding: tuple[ContractId, ContractVersion]
    state: BaseModel
    state_wire: str
    inputs: tuple[tuple[InvocationRecord, BaseModel], ...]
    input_wire: str | None
    group: AcceptedCallGroup


def _verify_replay(slots: InvocationSlots, parent: InvocationRecord,
                   requests: tuple[Dispatch, ...], children: tuple[InvocationRecord, ...]) -> None:
    existing = {child.call_key: child for child in children}
    if (len(existing) != len(children) or len(requests) != len(existing)
            or existing.keys() != {request.key for request in requests}):
        raise ValueError("conflicting replay of CALL group")
    for request in requests:
        child = existing[request.key]
        if (child.node_id != request.target.node_id or
                child.input != slots.write(child, Slot.INPUT, request.input, request.target.input_type, caller=parent)):
            raise ValueError("conflicting replay of CALL key")


def prepare(allocation: Allocation, parent: InvocationRecord,
            outcome: SuspendedCall[BaseModel] | CallGroup[BaseModel], prepared: BaseModel | None) -> PreparedCall | None:
    slots = allocation.slots
    contract = allocation.plan.registrations[parent.node_id].contract
    continuation = contract.continuation
    if continuation is None:
        raise TypeError("undeclared invocation outcome")
    state, requests = admit_call(outcome, continuation.state_type, contract.calls, protected=slots.protected is not None)
    binding = (continuation.contract_id, continuation.version)
    existing = slots.graph.call_children(parent, parent.step_index)
    if existing or parent.status == Status.WAITING_CALLS:
        if (not existing or parent.status != Status.WAITING_CALLS or parent.state_contract != binding or
                parent.continuation != slots.write(parent, Slot.CONTINUATION, state, continuation.state_type)):
            raise ValueError("conflicting replay of CALL group")
        _verify_replay(slots, parent, requests, existing)
        return None
    input_wire = slots.write(parent, Slot.INPUT, prepared, contract.input_type) if prepared is not None else None
    # The draft's continuation contract is part of its protected producer address.
    parent.state_contract = binding
    wire = slots.write(parent, Slot.CONTINUATION, state, continuation.state_type)
    children = allocation.allocate_children(tuple(request.target.node_id for request in requests))
    inputs = tuple(_bind_child(slots, parent, child, request) for child, request in zip(children, requests, strict=True))
    address = CallStep(execution_id=parent.execution_id, caller=parent.invocation_id, step=parent.step_index)
    members = tuple(
        CallMember(key=request.key, invocation_id=child.invocation_id, node_id=request.target.node_id,
                   contract_id=request.target.contract_id, version=request.target.version)
        for request, (child, _) in zip(requests, inputs, strict=True)
    )
    return PreparedCall(binding, state, wire, inputs, input_wire, AcceptedCallGroup(address=address, members=members))
