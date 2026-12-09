"""Two-phase cancellation: close admission, drain, then release and record terminal."""
import asyncio

from pydantic import BaseModel, TypeAdapter, PositiveInt

from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationPhase
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord, OperationCancellationReason, OperationCancelled
from app.dataModel.identity.uid import EntityUid
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow
from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents



from app.db.repositories.sqlite.artifacts.leaseAdmission import SqliteArtifactAdmission
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore
from app.application.artifacts.storage.stageAttemptStore import IStageExecutionDrain

class SqliteArtifactCancellation[R: SnapshotApplyResult[BaseModel]]:
    def __init__(self, admission: SqliteArtifactAdmission[R], scopes: SqliteArtifactScope,
                 catalog: SqliteArtifactCatalog, operations: SqliteOperationStore[R],
                 stage_drain: IStageExecutionDrain) -> None:
        self._admission_store = admission
        self._scopes, self._catalog, self._access = scopes, catalog, scopes.access
        self._operations, self._stage_drain = operations, stage_drain

    async def cancel(self, operation_id: EntityUid, fence: int) -> OperationRecord[R]:
        fence = TypeAdapter(PositiveInt).validate_python(fence, strict=True)
        outcome = OperationCancelled(operation_id=operation_id, reason=OperationCancellationReason.REQUESTED)
        async with self._admission_store._transaction(operation_id) as scope:
            record = await self._admission_store._record(scope, operation_id)
            if record.fence != fence:
                raise ValueError("stale cancellation fence")
            if record.terminal is not None:
                return record
            if record.phase in (OperationPhase.APPLYING, OperationPhase.RECOVERY_REQUIRED):
                raise OperationBusyError("publication owner quiescence is unproven")
            await self._operations._evidence.check(scope, outcome)
            lease = OperationLeaseRef(operation_id=operation_id, world_uid=record.world_uid, kind=record.kind,
                preparation_fingerprint=record.preparation_fingerprint, fence=fence)
            await self._admission_store._close(scope, lease)
        while True:
            async with self._scopes.read_scope() as read:
                if not await self._stage_drain.is_drained(read, operation_id):
                    raise OperationBusyError("operation still has full stage executions")
                busy = await self._catalog._writers(read, operation_id)
            if not busy:
                break
            await asyncio.sleep(0.05)
        async with self._admission_store._transaction(operation_id) as scope:
            record = await self._admission_store._record(scope, operation_id)
            if record.fence != fence:
                raise ValueError("stale cancellation fence")
            if record.terminal is not None:
                return record
            if record.phase in (OperationPhase.APPLYING, OperationPhase.RECOVERY_REQUIRED):
                raise OperationBusyError("publication owner quiescence is unproven")
            if await self._catalog._writers(scope, operation_id):
                raise OperationBusyError("operation still has writers")
            await self._stage_drain.assert_drained(scope, operation_id)
            await self._operations._evidence.check(scope, outcome)
            admission = await self._admission_store._admission(scope, operation_id)
            if admission is not None and admission.admission_open:
                raise PublicationInfrastructureError("cancellation admission reopened")
            releases: list[ArtifactHolderEventRow] = []
            for ref in record.leased_artifacts:
                row = await self._catalog._find(scope, ref)
                if row is None:
                    raise PublicationInfrastructureError("missing held artifact")
                holds = await SqliteArtifactHolderEvents.chain(self._access, scope, row.artifact_id)
                for hold in holds:
                    if hold.operation_id == operation_id and hold.event_kind is ArtifactHolderEventKind.ACQUIRE:
                        if hold.fence != fence:
                            raise ValueError("operation holds have another fence")
                        releases.append(hold)
            for hold in releases:
                await SqliteArtifactHolderEvents.append(self._access, scope, hold, ArtifactHolderEventKind.RELEASE)
            await self._operations.record_terminal(scope, outcome)
            return await self._admission_store._record(scope, operation_id)
