from dataclasses import dataclass, field
from enum import IntEnum
from typing import Protocol
from uuid import UUID

from app.application.engine import invocationTransitions
from app.dataModel.engine.dag.errors.callBindingIssue import CallBindingIssue
from app.dataModel.engine.dag.identity import ExecutionId, WaitId
from app.dataModel.engine.dag.invocations.callBinding import binding_issues
from app.dataModel.engine.dag.invocations.record import ExecutionCheckpointStatus, ExecutionStopIntent, InvocationGraph, StopOutcome


class OwnershipConflict(RuntimeError):
    pass


class CheckpointChanged(OwnershipConflict):
    """A different snapshot won the race before ownership was acquired."""


class RestoreFailure(ValueError):
    def __init__(self, message: str, *, issues: tuple[CallBindingIssue, ...] = ()) -> None:
        super().__init__(message)
        self.issues = issues


def require_call_bindings(graph: InvocationGraph) -> None:
    issues = binding_issues(graph)
    if issues:
        raise RestoreFailure("inconsistent CALL bindings", issues=issues)


class CheckpointVersion(IntEnum):
    LEGACY = 2
    LEGACY_STOPPING = 3
    LEGACY_FINAL = 4
    ACTIVE = 5
    STOPPING = 6
    FINAL = 7


@dataclass(frozen=True)
class CloseReceipt:
    store_id: UUID
    execution_id: ExecutionId
    stop_revision: int


class PackCloser(Protocol):
    async def read_closed(self, command: ExecutionStopIntent) -> CloseReceipt | None: ...
    async def close(self, command: ExecutionStopIntent) -> CloseReceipt: ...


@dataclass(frozen=True)
class Claim:
    execution_id: ExecutionId
    owner_id: str
    fence: int


@dataclass(frozen=True)
class Checkpoint:
    revision: int
    status: ExecutionCheckpointStatus
    blob: bytes
    stop_intent: ExecutionStopIntent | None = None

    final_revision: int | None = None
    version: CheckpointVersion = field(default=CheckpointVersion.ACTIVE, kw_only=True)
    envelope_checksum: str | None = field(default=None, kw_only=True)

    def checked_graph(self) -> InvocationGraph:
        try:
            graph = InvocationGraph.model_validate_json(self.blob)
        except ValueError as exc:
            raise RestoreFailure("invalid invocation graph") from exc
        require_call_bindings(graph)
        return graph

    def confirm_closed(self, revision: int, closed: CloseReceipt) -> ExecutionStopIntent:
        intent = self.stop_intent
        if (intent is None or self.final_revision is not None or revision != self.revision
                or revision != intent.stop_revision or closed != CloseReceipt(intent.store_id, intent.execution_id, revision)):
            raise OwnershipConflict("CLOSED does not match current stop intent")
        return intent

    def replay_stop(self, revision: int, outcome: StopOutcome) -> ExecutionStopIntent:
        intent = self.stop_intent
        if (intent is None or self.revision != intent.stop_revision
                or intent.stop_revision != revision + 1 or intent.outcome != outcome):
            raise OwnershipConflict("conflicting stop intent or revision")
        return intent

    def with_cancelled_child(self, wait_id: WaitId) -> "Checkpoint":
        graph = self.checked_graph()
        wait = graph.waits[wait_id]
        child = graph.records[wait.invocation_id]
        if graph.cancellation is not None or wait.accepted is not None or wait.step_index != child.step_index:
            raise ValueError("wait is not cancellable")
        invocationTransitions.cancel_wait(graph, child)
        require_call_bindings(graph)
        return Checkpoint(self.revision + 1, graph.checkpoint_status(), graph.model_dump_json().encode())


class ExecutionStore(Protocol):
    async def get_store_id(self) -> UUID: ...
    async def create(self, execution_id: ExecutionId, blob: bytes) -> None: ...
    async def load(self, execution_id: ExecutionId) -> Checkpoint: ...
    async def claim(self, execution_id: ExecutionId, owner_id: str, seconds: int, *, expected: Checkpoint) -> Claim: ...
    async def load_claimed(self, claim: Claim) -> Checkpoint: ...
    async def record_stop_intent(self, claim: Claim, revision: int, outcome: StopOutcome) -> ExecutionStopIntent: ...
    async def finalize(self, claim: Claim, revision: int, closed: CloseReceipt) -> Checkpoint: ...
    async def checkpoint(self, claim: Claim, revision: int, status: ExecutionCheckpointStatus, blob: bytes) -> int: ...
    async def cancel_child(self, execution_id: ExecutionId, revision: int, wait_id: WaitId) -> bool:
        """Publish a single validated wait cancellation by revision CAS, preserving the current lease."""
        ...
    async def cancel(self, execution_id: ExecutionId, revision: int, blob: bytes) -> bool:
        """Atomically publish cancellation and revoke the current fence if revision still matches."""
        ...
    async def renew(self, claim: Claim, seconds: int) -> None: ...
    async def release(self, claim: Claim) -> None: ...
