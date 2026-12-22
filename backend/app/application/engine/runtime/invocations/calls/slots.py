"""Invocation payload admission against one graph and its matching evidence."""

from dataclasses import dataclass

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.invocations.calls.livePayloads import LivePayloads
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues, round_trip
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot as Slot
from app.dataModel.validation.immutableValue import validate_immutable


def encode(value: BaseModel, expected: type[BaseModel]) -> str:
    if not isinstance(value, expected):
        raise TypeError("invocation payload differs from registered type")
    validate_immutable(value)
    wire, _ = round_trip(value, expected)
    return wire


@dataclass(frozen=True)
class InvocationSlots:
    graph: InvocationGraph
    protected: ProtectedValues | None

    def prepare_error(self, record: InvocationRecord, error: NodeError,
                      variant: tuple[int, type[NodeError]]) -> str:
        self.require_owned(record)
        index, expected = variant
        if self.protected is None:
            return encode(error, expected)
        candidate = record.model_copy()
        candidate.error_index = index
        return self.protected.encode(candidate, Slot.TERMINAL, error, expected)

    def require_owned(self, record: InvocationRecord) -> None:
        if not self.graph.owns(record):
            raise RestoreFailure("foreign invocation record")

    def write(self, record: InvocationRecord, slot: Slot, value: BaseModel, expected: type[BaseModel],
              *, caller: InvocationRecord | None = None) -> str:
        self.require_owned(record)
        if caller is not None:
            self.require_owned(caller)
        if self.protected is not None:
            return self.protected.encode(record, slot, value, expected, caller=caller)
        return encode(value, expected)

    def read[T: BaseModel](self, record: InvocationRecord, slot: Slot, expected: type[T], live: LivePayloads) -> T:
        if self.graph.identity_required or self.protected is not None:
            self.require_owned(record)
        if self.protected is not None:
            self.protected.check_identity(self.graph)
        wire = slot.require(record)
        value = live.require(record, slot, expected) if self.graph.identity_required else None
        if self.protected is not None:
            return self.protected.decode(record, slot, wire, expected, live=value)
        return value if value is not None else expected.model_validate_json(wire)
