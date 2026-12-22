"""Execution-local evidence for protected invocation slots. No storage format is implied."""

from collections.abc import Generator
from contextlib import contextmanager
from copy import copy
from dataclasses import dataclass
from functools import cache
from typing import NamedTuple

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.invocations.calls.join import check_joins
from app.application.engine.runtime.invocations.valueProjection import ProjectedValue, Variants, fingerprint, project
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.identity import (
    ContractId, ContractVersion, ExecutionId, InvocationId, NodeId, PlanInstanceId, PlanRevision,
)
from app.dataModel.engine.dag.invocations.callBinding import CallMember, CallStep, child_binding
from app.dataModel.engine.dag.invocations.projection import Projection, ProjectionFormat
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot as Slot, InvocationStatus
from app.dataModel.fields.validatedFieldPath import ValidatedFieldPath


@cache
def _slot_projection(slot: Slot) -> Projection:
    return project(slot.path, ValidatedFieldPath).data


def round_trip[T: BaseModel](value: BaseModel, expected: type[T]) -> tuple[str, T]:
    """One invocation codec for the standard and protected paths."""
    wire = value.model_dump_json(round_trip=True)
    return wire, expected.model_validate_json(wire)


def error_variant[E: NodeError](types: tuple[type[E], ...], index: int) -> type[E]:
    if type(index) is not int or not 0 <= index < len(types):
        raise RestoreFailure("invalid invocation error index")
    return types[index]


class _StaticAddress(NamedTuple):
    execution: ExecutionId
    invocation: InvocationId
    node: NodeId
    contract: ContractId
    version: ContractVersion


class _Binding(NamedTuple):
    address: _StaticAddress | tuple[CallStep, CallMember]
    instance: PlanInstanceId
    state_contract: tuple[ContractId, ContractVersion] | None
    error_index: int | None

    def projection(self) -> tuple[object, ...]:
        if isinstance(self.address, _StaticAddress):
            execution, invocation, node, contract, version = self.address
            return (execution, invocation, self.instance, node, contract, version, None, None, None,
                    self.state_contract, self.error_index)
        step, member = self.address
        return (step.execution_id, member.invocation_id, self.instance, member.node_id,
                member.contract_id, member.version, step.caller, step.step, member.key,
                self.state_contract, self.error_index)


def _binding(record: InvocationRecord, slot: Slot) -> _Binding:
    call = child_binding(record)
    if call is None and any(item is not None for item in (record.caller_invocation_id, record.caller_step, record.call_key)):
        raise RestoreFailure("partial protected CALL binding")
    return _Binding(
        call or _StaticAddress(record.execution_id, record.invocation_id, record.node_id, record.contract_id, record.version),
        record.plan_instance_id,
        record.state_contract if slot is Slot.CONTINUATION else None,
        record.error_index if slot is Slot.TERMINAL else None,
    )


class _Origin(NamedTuple):
    binding: _Binding
    slot: Slot
    pass_number: int
    producer: InvocationId
    revision: PlanRevision
    step: int
    attempt: int

    def digest(self, format: ProjectionFormat, value: ProjectedValue) -> str:
        address = (self.binding.projection(), _slot_projection(self.slot), self.pass_number,
                   self.producer, self.revision, self.step, self.attempt)
        return fingerprint(format, address, value.data)


@dataclass(frozen=True)
class _Evidence:
    origin: _Origin
    model: type[BaseModel]
    digest: str
    wire: str
    format: ProjectionFormat
    variants: Variants

    def matches(self, value: ProjectedValue) -> bool:
        return self.variants == value.variants and self.origin.digest(self.format, value) == self.digest


@dataclass(frozen=True)
class _EmptyReturn:
    origin: _Origin
    status: InvocationStatus
    format: ProjectionFormat


class ProtectedValues:
    def __init__(self, execution_id: ExecutionId, format: ProjectionFormat):
        self.execution_id = execution_id
        self.format = ProjectionFormat.model_validate(format)
        self._pass_number: int | None = None
        self._identity_required: bool | None = None
        self._slots: dict[tuple[InvocationId, Slot], _Evidence | _EmptyReturn] = {}
        self._producers: dict[InvocationId, int] = {}
        self._root: InvocationId | None = None

    def start(self, graph: InvocationGraph) -> None:
        if graph.execution_id != self.execution_id or graph.records or self._root is not None:
            raise RestoreFailure("protected values require a fresh execution")
        self._root = graph.root
        self._pass_number = graph.pass_number
        self._identity_required = graph.identity_required

    def register(self, record: InvocationRecord, graph: InvocationGraph) -> None:
        self._producers[record.invocation_id] = graph.pass_number

    @contextmanager
    def stage(self) -> Generator["ProtectedValues"]:
        # Immutable evidence can be shared until the graph transition succeeds.
        draft = copy(self)
        draft._slots = self._slots.copy()
        draft._producers = self._producers.copy()
        yield draft
        self._root = draft._root
        self._pass_number = draft._pass_number
        self._identity_required = draft._identity_required
        self._slots = draft._slots
        self._producers = draft._producers

    def check_identity(self, graph: InvocationGraph) -> None:
        if graph.identity_required is not self._identity_required:
            raise RestoreFailure("protected identity policy changed")

    def check_graph(self, graph: InvocationGraph, *, restoring: bool = False) -> None:
        self.check_identity(graph)
        check_joins(graph)
        if graph.execution_id != self.execution_id or graph.pass_number != self._pass_number:
            raise RestoreFailure("protected execution or pass changed")
        if restoring and graph.identity_required and any(not r.status.is_terminal for r in graph.records.values()):
            raise RestoreFailure("identity-required invocation cannot resume from checkpoint")
        if graph.waits or graph.session is not None or graph.response is not None:
            raise RestoreFailure("unbound protected checkpoint section")
        if self._producers.keys() != graph.records.keys() or self._root != graph.root:
            raise RestoreFailure("changed protected producer set")
        for key, record in graph.records.items():
            if record.invocation_id != key or not graph.owns(record):
                raise RestoreFailure("protected invocation changed key")
            if record.caller_invocation_id is not None and record.input is None:
                raise RestoreFailure("missing protected CALL input")
            for slot in Slot:
                wire = slot.field.select(record)
                if wire is None:
                    if slot is Slot.TERMINAL and record.status.is_terminal:
                        proof = self._slots.get((key, slot))
                        if (not isinstance(proof, _EmptyReturn) or proof.format != self.format
                                or proof.status is not record.status or proof.origin != self._origin(record, slot)):
                            raise RestoreFailure("missing or changed protected RETURN")
                    elif (key, slot) in self._slots:
                        raise RestoreFailure("missing protected slot")
                else:
                    origin = self._require(record, slot, wire).origin
                    if origin.producer != record.invocation_id:
                        caller = graph.records.get(origin.producer)
                        if (caller is None or origin.producer != record.caller_invocation_id
                                or origin.step != record.caller_step or origin.step > caller.step_index
                                or origin.attempt > caller.attempt_counter):
                            raise RestoreFailure("protected CALL changed producer")

    def next_pass(self, graph: InvocationGraph, pending: set[InvocationId]) -> None:
        self._pass_number = graph.pass_number
        self._root = graph.root
        for key in pending:
            self._producers[key] = graph.pass_number
            for slot in Slot:
                self._slots.pop((key, slot), None)

    def _origin(self, record: InvocationRecord, slot: Slot, caller: InvocationRecord | None = None) -> _Origin:
        producer = caller or record
        if record.execution_id != self.execution_id or producer.execution_id != self.execution_id:
            raise RestoreFailure("foreign protected execution")
        if record.invocation_id not in self._producers:
            raise RestoreFailure("unregistered protected producer")
        return _Origin(_binding(record, slot), slot, self._producers[record.invocation_id],
                       producer.invocation_id, producer.plan_revision, producer.step_index, producer.attempt_counter)

    def record_empty_return(self, record: InvocationRecord, status: InvocationStatus) -> None:
        key = (record.invocation_id, Slot.TERMINAL)
        if (status not in (InvocationStatus.CANCELLED, InvocationStatus.FAILED)
                or record.terminal is not None or record.error_index is not None or key in self._slots):
            raise RestoreFailure("inconsistent protected RETURN without payload")
        self._slots[key] = _EmptyReturn(self._origin(record, Slot.TERMINAL), status, self.format)

    def _require(self, record: InvocationRecord, slot: Slot, wire: str) -> _Evidence:
        proof = self._slots.get((record.invocation_id, slot))
        if not isinstance(proof, _Evidence) or proof.format != self.format or proof.wire != wire:
            raise RestoreFailure("missing or incompatible protected evidence")
        origin = proof.origin
        if (origin.binding != _binding(record, slot) or origin.slot is not slot
                or origin.pass_number != self._producers.get(record.invocation_id)
                or record.execution_id != self.execution_id):
            raise RestoreFailure("protected value changed address")
        if slot is Slot.TERMINAL:
            status = InvocationStatus.SUCCEEDED if record.error_index is None else InvocationStatus.FAILED
            if (record.status != status or record.plan_revision != origin.revision
                    or record.attempt_counter != origin.attempt or record.step_index != origin.step):
                raise RestoreFailure("protected RETURN changed producer")
        elif origin.producer == record.invocation_id:
            if origin.attempt > record.attempt_counter or origin.step > record.step_index:
                raise RestoreFailure("protected value predates its producer")
            if slot is Slot.CONTINUATION:
                waiting = record.status is InvocationStatus.WAITING_CALLS
                expected_step = origin.step if waiting else origin.step + 1
                if record.step_index != expected_step:
                    raise RestoreFailure("protected continuation changed step")
                if waiting and (record.attempt_counter != origin.attempt or record.plan_revision != origin.revision):
                    raise RestoreFailure("protected waiting CALL changed producer")
        return proof

    def return_step(self, graph: InvocationGraph, parent: InvocationRecord) -> int:
        self.check_graph(graph)
        if (not graph.owns(parent) or parent.continuation is None
                or parent.status not in (InvocationStatus.READY, InvocationStatus.RUNNING)):
            raise RestoreFailure("missing protected resume address")
        return self._require(parent, Slot.CONTINUATION, parent.continuation).origin.step

    def encode(self, record: InvocationRecord, slot: Slot, value: BaseModel, expected: type[BaseModel],
               *, caller: InvocationRecord | None = None) -> str:
        origin = self._origin(record, slot, caller)
        if caller is not None and (slot is not Slot.INPUT or record.caller_invocation_id != caller.invocation_id
                                   or record.caller_step != caller.step_index or record.call_key is None):
            raise RestoreFailure("foreign protected CALL")
        source = project(value, expected)
        key = (record.invocation_id, slot)
        previous = self._slots.get(key)
        if previous is None and slot is Slot.INPUT and record.caller_invocation_id is not None and caller is None:
            raise RestoreFailure("missing protected CALL producer")
        if previous is not None and not (slot is Slot.CONTINUATION and previous.origin.step < origin.step):
            wire = slot.field.select(record)
            if wire is None or self._require(record, slot, wire).model is not expected:
                raise RestoreFailure("conflicting protected replay")
            if not isinstance(previous, _Evidence) or not previous.matches(source):
                raise RestoreFailure("changed protected replay value")
            return wire
        digest = origin.digest(self.format, source)
        wire, restored = round_trip(value, expected)
        if project(restored, expected) != source or project(value, expected) != source:
            raise ValueError("invocation codec changed protected value")
        self._slots[key] = _Evidence(origin, expected, digest, wire, self.format, source.variants)
        return wire

    def decode[T: BaseModel](self, record: InvocationRecord, slot: Slot, wire: str, expected: type[T],
                             *, live: T | None = None) -> T:
        proof = self._require(record, slot, wire)
        if proof.model is not expected or wire != slot.field.select(record):
            raise RestoreFailure("protected value changed slot or variant")
        try:
            value = live if live is not None else expected.model_validate_json(wire)
            if not proof.matches(project(value, expected)):
                raise ValueError("changed structural projection")
            return value
        except Exception as exc:
            raise RestoreFailure("invalid restored protected value") from exc
