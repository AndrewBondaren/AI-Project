from asyncio import Lock
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Never

from app.application.engine import invocationTransitions
from app.application.engine.contracts.invocation.executionStore import (
    Claim, ExecutionStore, OwnershipConflict, RestoreFailure, require_call_bindings,
)
from app.application.engine.contracts.invocation.inputWait import InputConflict
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.dataModel.engine.dag.invocations.record import ExecutionStopIntent, InvocationGraph, InvocationStatus, StopOutcome

if TYPE_CHECKING:
    from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator


class ExecutionStopping(RuntimeError):
    """The recovery owner reached the F2 boundary with this durable intent."""

    def __init__(self, intent: ExecutionStopIntent) -> None:
        self.intent = intent
        super().__init__(f"execution {intent.execution_id} stopping at revision {intent.stop_revision}")


@dataclass
class OwnedExecution:
    store: ExecutionStore
    claim: Claim
    revision: int
    graph: InvocationGraph
    lease_seconds: int
    live_coordinator: "InvocationCoordinator | None" = None

    _writes: Lock = field(default_factory=Lock, init=False)

    async def stop(self, outcome: StopOutcome) -> Never:
        async with self._writes:
            intent = await self.store.record_stop_intent(self.claim, self.revision, outcome)
        raise ExecutionStopping(intent)

    async def save(self) -> None:
        async with self._writes:
            await self._checkpoint()
            # The write may have committed before its caller was suspended past lease expiry.
            # Keep this check outside the checkpoint retry loop.
            await self.store.load_claimed(self.claim)

    async def _checkpoint(self) -> None:
        retried_revision: int | None = None
        while True:
            require_call_bindings(self.graph)
            blob = CheckpointCodec.encode(self.graph)
            status = self.graph.checkpoint_status()
            await self.store.renew(self.claim, self.lease_seconds)
            try:
                self.revision = await self.store.checkpoint(
                    self.claim, self.revision, status, blob,
                )
                return
            except OwnershipConflict:
                saved = await self.store.load(self.claim.execution_id)
                if saved.stop_intent is not None:
                    raise
                latest = saved.checked_graph()
                if latest.execution_id != self.claim.execution_id:
                    raise RestoreFailure("foreign cancellation checkpoint")
                # A slow SQLite commit of renew can consume a short working lease.
                # Retry once at this revision. Renew still checks owner and fence.
                if saved.revision == self.revision and retried_revision != self.revision:
                    retried_revision = self.revision
                    continue
                if saved.revision <= self.revision:
                    raise
                # Only a child cancellation can advance the revision while we still own this fence.
                await self.store.renew(self.claim, self.lease_seconds)
                cancelled = [wait for wait in latest.waits.values() if wait.accepted is None
                             and latest.records[wait.invocation_id].status == InvocationStatus.CANCELLED
                             and self.graph.records[wait.invocation_id].status != InvocationStatus.CANCELLED]
                if len(cancelled) != saved.revision - self.revision:
                    raise
                for wait in cancelled:
                    if self.graph.waits[wait.wait_id].accepted is not None:
                        raise InputConflict("child wait was cancelled") from None
                    invocationTransitions.cancel_wait(self.graph, self.graph.records[wait.invocation_id])
                self.revision = saved.revision
