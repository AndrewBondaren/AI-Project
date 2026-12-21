"""Live references belonging to a single coordinator generation."""

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.dataModel.engine.dag.identity import InvocationId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot as Slot


@dataclass(frozen=True)
class _Address:
    attempt: int
    revision: PlanRevision
    step: int

    @classmethod
    def of(cls, record: InvocationRecord) -> "_Address":
        return cls(attempt=record.attempt_counter, revision=record.plan_revision, step=record.step_index)


@dataclass(frozen=True)
class _Payload:
    address: _Address
    wire: str
    value: BaseModel

    def matches(self, record: InvocationRecord, slot: Slot) -> bool:
        return self.address == _Address.of(record) and self.wire == slot.field.select(record)


class LivePayloads:
    def __init__(self) -> None:
        self._items: dict[tuple[InvocationId, Slot], _Payload] = {}

    def __bool__(self) -> bool:
        return bool(self._items)

    def clear(self) -> None:
        self._items.clear()

    def discard(self, record: InvocationRecord, slot: Slot) -> None:
        self._items.pop((record.invocation_id, slot), None)

    def remember(self, record: InvocationRecord, slot: Slot, value: BaseModel) -> None:
        self._items[record.invocation_id, slot] = _Payload(
            address=_Address.of(record), wire=slot.require(record), value=value,
        )

    def require[T: BaseModel](self, record: InvocationRecord, slot: Slot, expected: type[T]) -> T:
        saved = self._items.get((record.invocation_id, slot))
        if saved is None or not saved.matches(record, slot) or not isinstance(saved.value, expected):
            raise RestoreFailure("identity-required invocation lost its live payload")
        return saved.value

    @contextmanager
    def transition(self, record: InvocationRecord) -> Generator[None]:
        retained: dict[Slot, BaseModel] = {}
        for slot in (Slot.INPUT, Slot.CONTINUATION):
            saved = self._items.get((record.invocation_id, slot))
            if saved is not None:
                if not saved.matches(record, slot):
                    raise RestoreFailure("stale live payload cannot cross invocation transition")
                retained[slot] = saved.value
        yield
        for slot, value in retained.items():
            self.remember(record, slot, value)
