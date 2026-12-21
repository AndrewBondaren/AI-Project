"""Allocate invocation closures and publish a CALL only after checking the whole group."""

from collections.abc import Callable
from copy import copy
from typing import TYPE_CHECKING

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import CallGroup, Dispatch, SuspendedCall
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.dataModel.engine.dag.identity import NodeId, PlanInstanceId, call_plan_instance, invocation_id
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status

if TYPE_CHECKING:
    from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator


type _Remember = Callable[[InvocationRecord, Slot, BaseModel], None]


def allocate(owner: "InvocationCoordinator", node_id: NodeId, instance: PlanInstanceId) -> InvocationRecord:
    plan, graph = owner.plan, owner.graph
    plan.require_standard(node_id)
    key = invocation_id(instance, node_id)
    if key in graph.records:
        existing = graph.records[key]
        if (existing.execution_id != graph.execution_id or existing.invocation_id != key
                or existing.plan_instance_id != instance or existing.node_id != node_id):
            raise RestoreFailure("invocation record does not match the requested address")
        return existing
    deps = tuple(allocate(owner, dep, instance).invocation_id for dep in plan.nodes[node_id].node.deps)
    if len(graph.records) >= owner.limit:
        raise ValueError("invocation limit exceeded")
    contract = plan.registrations[node_id].contract
    record = InvocationRecord(execution_id=graph.execution_id, invocation_id=key, node_id=node_id,
                              plan_instance_id=instance, plan_revision=graph.revision, contract_id=contract.contract_id,
                              version=contract.version, dependency_bindings=deps)
    graph.records[key] = record
    if owner.protected is not None:
        owner.protected.register(record, graph)
    return record


def _check_replay(owner: "InvocationCoordinator", parent: InvocationRecord,
                  requests: tuple[Dispatch, ...], children: tuple[InvocationRecord, ...]) -> None:
    existing = {child.call_key: child for child in children}
    if (len(existing) != len(children) or len(requests) != len(existing)
            or existing.keys() != {request.key for request in requests}):
        raise ValueError("conflicting replay of CALL group")
    for request in requests:
        child = existing[request.key]
        if (child.node_id != request.target.node_id or
                child.input != owner.encode_slot(child, Slot.INPUT, request.input, request.target.input_type, caller=parent)):
            raise ValueError("conflicting replay of CALL key")


def _create_children(owner: "InvocationCoordinator", parent: InvocationRecord,
                     requests: tuple[Dispatch, ...]) -> list[tuple[InvocationRecord, BaseModel]]:
    children: list[tuple[InvocationRecord, BaseModel]] = []
    for request in requests:
        instance = call_plan_instance(len(owner.graph.records))
        if owner.protected is not None and any(r.plan_instance_id == instance for r in owner.graph.records.values()):
            raise RestoreFailure("protected CALL instance already exists")
        child = allocate(owner, request.target.node_id, instance)
        child.caller_invocation_id = parent.invocation_id
        child.caller_step = parent.step_index
        child.call_key = request.key
        child.input = owner.encode_slot(child, Slot.INPUT, request.input, request.target.input_type, caller=parent)
        children.append((child, request.input))
    parent.status = Status.WAITING_CALLS
    return children


def submit(owner: "InvocationCoordinator", parent: InvocationRecord,
           outcome: SuspendedCall[BaseModel] | CallGroup[BaseModel], effect: StepEffect | None,
           remember: _Remember) -> None:
    contract = owner.plan.registrations[parent.node_id].contract
    continuation = contract.continuation
    if continuation is None:
        raise TypeError("undeclared invocation outcome")
    requests = outcome.requests if isinstance(outcome, CallGroup) else (outcome,)
    if any(request.target not in contract.calls for request in requests):
        raise TypeError("undeclared CALL target")
    protected = owner.protected
    if protected is not None:
        protected.check_graph(owner.graph)
        if owner.graph.records.get(parent.invocation_id) is not parent:
            raise RestoreFailure("foreign protected CALL parent")
        protected.admit_call(outcome.state, continuation.state_type, requests)

    binding = (continuation.contract_id, continuation.version)
    existing = owner.children(parent, parent.step_index)
    if existing:
        if (parent.status != Status.WAITING_CALLS or parent.state_contract != binding or
                parent.continuation != owner.encode_slot(parent, Slot.CONTINUATION, outcome.state, continuation.state_type)):
            raise ValueError("conflicting replay of CALL group")
        _check_replay(owner, parent, requests, existing)
        return

    if protected is None:
        if effect is not None:
            owner.record_effect(parent, effect)
        parent.continuation = owner.encode_slot(parent, Slot.CONTINUATION, outcome.state, continuation.state_type)
        parent.state_contract = binding
        children = _create_children(owner, parent, requests)
    else:
        # Codecs see only the committed graph. Publish live references after every check passes.
        with protected.stage_call() as evidence:
            draft = copy(owner)
            draft.protected = evidence
            draft.graph = owner.graph.model_copy()
            draft.graph.records = owner.graph.records.copy()
            candidate = parent.model_copy()
            draft.graph.records[parent.invocation_id] = candidate
            if effect is not None:
                draft.record_effect(candidate, effect, retain=False)
            candidate.state_contract = binding
            candidate.continuation = draft.encode_slot(candidate, Slot.CONTINUATION, outcome.state, continuation.state_type)
            children = _create_children(draft, candidate, requests)
            evidence.check_graph(draft.graph)
            parent.input = candidate.input
            parent.state_contract = candidate.state_contract
            parent.continuation = candidate.continuation
            parent.diagnostics = candidate.diagnostics
            parent.reads = candidate.reads
            parent.domain_reads = candidate.domain_reads
            parent.status = candidate.status
            draft.graph.records[parent.invocation_id] = parent
            owner.graph.records.update(draft.graph.records)
        if effect is not None and effect.prepared is not None:
            remember(parent, Slot.INPUT, effect.prepared)
    remember(parent, Slot.CONTINUATION, outcome.state)
    for child, value in children:
        remember(child, Slot.INPUT, value)
