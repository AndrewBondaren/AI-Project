"""Persistent lease/fence bookkeeping and writer claims; no scheduler or TTL inference."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol
from pydantic import BaseModel
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef, StagingReservation
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.identity.uid import EntityUid
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult


class IArtifactLeases[R: SnapshotApplyResult[BaseModel]](Protocol):
    @property
    def record_model(self) -> type[OperationRecord[R]]: ...

    def require_standalone(self) -> None: ...

    async def open_operation(self, operation_id: EntityUid, world_uid: EntityUid, kind: OperationKind,
                             preparation_fingerprint: RevisionHex) -> OperationLeaseRef: ...
    async def assert_writable(self, lease: OperationLeaseRef) -> None: ...
    def writer(self, reservation: StagingReservation) -> AbstractAsyncContextManager[None]:
        """Acquire/release a fenced writer claim; cancel must drain claims before release."""
        ...
    async def finish_preparation(self, lease: OperationLeaseRef, refs: tuple[ArtifactRef, ...]) -> OperationRecord[R]:
        """Atomically verify the full sealed/held set and close writer admission."""
        ...
    async def recover(self, operation_id: EntityUid) -> OperationRecord[R]:
        """Read terminal/commit markers before permitting an explicit fenced resume."""
        ...
    async def cancel(self, operation_id: EntityUid, fence: int) -> OperationRecord[R]:
        """Close admission; full claims refuse busy, local-only claims are awaited.

        OperationCancelled confirms release of this fenced operation's holds;
        published/retention holds survive. Other terminal results do not assert release.
        """
        ...
