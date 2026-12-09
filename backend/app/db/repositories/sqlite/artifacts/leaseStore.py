"""Durable staging admission and writer ownership."""

from pydantic import BaseModel

from app.application.artifacts.storage.stageAttemptStore import IStageExecutionDrain
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef, StagingReservation
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.identity.uid import EntityUid
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore



from contextlib import AbstractAsyncContextManager
from app.db.repositories.sqlite.artifacts.leaseAdmission import SqliteArtifactAdmission
from app.db.repositories.sqlite.artifacts.leaseWriter import SqliteArtifactWriter
from app.db.repositories.sqlite.artifacts.leaseCancellation import SqliteArtifactCancellation

class SqliteArtifactLeases[R: SnapshotApplyResult[BaseModel]]:
    def __init__(self, scopes: SqliteArtifactScope, operations: SqliteOperationStore[R],
                 artifacts: SqliteOperationArtifacts, *, stage_drain: IStageExecutionDrain) -> None:
        self._admission_store = SqliteArtifactAdmission(scopes, operations, artifacts, stage_drain=stage_drain)
        self._writer = SqliteArtifactWriter(scopes, self._admission_store._catalog)
        self._cancellation = SqliteArtifactCancellation(self._admission_store, scopes,
            self._admission_store._catalog, operations, stage_drain)
        self._scopes = scopes
        self._operations: SqliteOperationStore[R] = operations
        self._access = scopes.access
        self._catalog = self._admission_store._catalog
        self._stage_drain = stage_drain

    @property
    def record_model(self) -> type[OperationRecord[R]]:
        return self._admission_store.record_model

    def require_standalone(self) -> None:
        self._admission_store.require_standalone()

    async def open_operation(self, operation_id: EntityUid, world_uid: EntityUid, kind: OperationKind,
                             preparation_fingerprint: RevisionHex) -> OperationLeaseRef:
        return await self._admission_store.open_operation(operation_id, world_uid, kind, preparation_fingerprint)

    async def assert_writable(self, lease: OperationLeaseRef) -> None:
        await self._admission_store.assert_writable(lease)

    def writer(self, reservation: StagingReservation) -> AbstractAsyncContextManager[None]:
        return self._writer.writer(reservation)

    async def finish_preparation(self, lease: OperationLeaseRef, refs: tuple[ArtifactRef, ...]) -> OperationRecord[R]:
        return await self._admission_store.finish_preparation(lease, refs)

    async def recover(self, operation_id: EntityUid) -> OperationRecord[R]:
        return await self._admission_store.recover(operation_id)

    async def cancel(self, operation_id: EntityUid, fence: int) -> OperationRecord[R]:
        return await self._cancellation.cancel(operation_id, fence)
