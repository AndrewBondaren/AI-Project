"""Admission-time CALL addresses and their comparison with the recorded graph."""

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from app.dataModel.engine.dag.errors.callBindingIssue import CallBindingCode as Code, CallBindingIssue
from app.dataModel.engine.dag.identity import (
    CallKey, CallKeyValue, ContractIdValue, ContractVersionValue, ExecutionIdValue,
    InvocationId, InvocationIdValue, NodeIdValue, Ordinal,
)
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper

if TYPE_CHECKING:
    from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord


class CallStep(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    execution_id: ExecutionIdValue
    caller: InvocationIdValue
    step: Ordinal


class CallMember(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    key: CallKeyValue
    invocation_id: InvocationIdValue
    node_id: NodeIdValue
    contract_id: ContractIdValue
    version: ContractVersionValue


class AcceptedCallGroup(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    address: CallStep
    members: tuple[CallMember, ...] = Field(min_length=1)


def child_binding(record: "InvocationRecord") -> tuple[CallStep, CallMember] | None:
    if record.caller_invocation_id is None or record.caller_step is None or record.call_key is None:
        return None
    return (
        CallStep(execution_id=record.execution_id, caller=record.caller_invocation_id, step=record.caller_step),
        CallMember(key=record.call_key, invocation_id=record.invocation_id, node_id=record.node_id,
                   contract_id=record.contract_id, version=record.version),
    )


def _reachable(graph: "InvocationGraph") -> set[InvocationId]:
    """Previous passes may retain terminal records. Only the live closure may run."""
    seen: set[InvocationId] = set()
    pending = [graph.root]
    while pending:
        key = pending.pop()
        record = graph.records.get(key)
        if record is None or key in seen:
            continue
        seen.add(key)
        pending.extend(record.dependency_bindings)
        if record.accepted_call is not None and not record.status.is_terminal:
            pending.extend(member.invocation_id for member in record.accepted_call.members)
    return seen


def _compare(graph: "InvocationGraph", group: AcceptedCallGroup, expected: CallStep,
             errors: ValidatorAggregationHelper[CallBindingIssue]) -> set[InvocationId]:
    if group.address != expected:
        errors.add(CallBindingIssue(Code.CHANGED, expected_step=expected, actual_step=group.address))
    seen: set[InvocationId] = set()
    keys: set[CallKey] = set()
    for member in group.members:
        key = member.invocation_id
        if key in seen or member.key in keys:
            errors.add(CallBindingIssue(Code.DUPLICATE, group.address, member))
        seen.add(key)
        keys.add(member.key)
        child = graph.records.get(key)
        if child is None:
            errors.add(CallBindingIssue(Code.MISSING, group.address, member))
            continue
        actual = child_binding(child)
        if actual is None:
            errors.add(CallBindingIssue(Code.DETACHED, group.address, member, detached=key))
        elif actual != (group.address, member) or not graph.owns(child):
            errors.add(CallBindingIssue(Code.CHANGED, group.address, member, *actual))
    return seen


def matches_group(graph: "InvocationGraph", caller: "InvocationRecord", step: int, count: int) -> bool:
    group = caller.accepted_call
    if group is None or len(group.members) != count or graph.pending_call_step(caller) != step:
        return False
    errors = ValidatorAggregationHelper((CallBindingIssue,))
    expected = CallStep(execution_id=graph.execution_id, caller=caller.invocation_id, step=step)
    _compare(graph, group, expected, errors)
    return not errors.snapshot()


def binding_issues(graph: "InvocationGraph") -> tuple[CallBindingIssue, ...]:
    errors = ValidatorAggregationHelper((CallBindingIssue,))
    groups: dict[CallStep, set[InvocationId]] = {}
    for parent in graph.records.values():
        step = graph.pending_call_step(parent)
        group = parent.accepted_call
        if step is None:
            if group is not None and not parent.status.is_terminal:
                errors.add(CallBindingIssue(Code.EXTRA, actual_step=group.address))
            continue
        expected = CallStep(execution_id=graph.execution_id, caller=parent.invocation_id, step=step)
        if group is None:
            errors.add(CallBindingIssue(Code.MISSING, expected_step=expected))
            continue
        groups[expected] = _compare(graph, group, expected, errors)

    reachable = _reachable(graph)
    for key in sorted(graph.records):
        child = graph.records[key]
        if child.caller_invocation_id is not None and child.caller_step is not None:
            step = CallStep(execution_id=graph.execution_id, caller=child.caller_invocation_id, step=child.caller_step)
            if step in groups and key not in groups[step]:
                actual = child_binding(child)
                if actual is None:
                    errors.add(CallBindingIssue(Code.DETACHED, actual_step=step, detached=key))
                else:
                    errors.add(CallBindingIssue(Code.EXTRA, actual_step=actual[0], actual=actual[1]))
                continue
        if key not in reachable and not child.status.is_terminal:
            errors.add(CallBindingIssue(Code.DETACHED, detached=key))
    return errors.snapshot()
