"""Staging admission, preparation completion and read-only recovery checks."""
from dataclasses import replace

from pydantic import BaseModel, TypeAdapter

from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError
from app.application.artifacts.storage.stageAttemptStore import IStageExecutionDrain
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind, OperationPhase
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.identity.uid import EntityUid
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.db.models.artifacts.leaseRows import ArtifactLeaseEventRow
from app.db.models.snapshotCore.operationRows import PublicationOperationEventRow, PublicationOperationRow
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore
from app.db.repositories.sqlite.shared.validation.rowValues import _UID
from app.ids.deterministicIds import runtime_uid



from app.application.worldSnapshot.contracts.commitScope import CommitScope, CommitReadScope
from contextlib import AbstractAsyncContextManager
class SqliteArtifactAdmission[R: SnapshotApplyResult[BaseModel]]:
    def __init__(self, scopes: SqliteArtifactScope, operations: SqliteOperationStore[R],
                 artifacts: SqliteOperationArtifacts, *, stage_drain: IStageExecutionDrain) -> None:
        if type(stage_drain) is not SqliteStageExecutionDrain or stage_drain.access is not scopes.access:
            raise ValueError("lease full-stage drain must share access")
        self._stage_drain: IStageExecutionDrain = stage_drain
        self._catalog = SqliteArtifactCatalog(scopes, operations, artifacts,
                                              writer_claims=operations.writer_claims)
        self._scopes, self._operations, self._access = scopes, operations, scopes.access

    @property
    def record_model(self) -> type[OperationRecord[R]]:
        return self._operations.record_model

    def _transaction(self, operation_id: EntityUid) -> AbstractAsyncContextManager[CommitScope]:
        self._scopes._require_unbound()
        return self._scopes.commits.transaction(operation_id)

    def require_standalone(self) -> None:
        self._scopes._require_unbound()
        self._scopes.commits.registry.assert_available()
        conn = self._scopes.commits._db.main_conn
        from app.db.guardedConnection import GuardedConnection
        if not isinstance(conn, GuardedConnection) or conn.owns_unit_of_work or conn.owns_transaction:
            raise PublicationInfrastructureError("ambient artifact staging transaction is forbidden")

    async def _record(self, scope: CommitScope | CommitReadScope, operation_id: EntityUid) -> OperationRecord[R]:
        record = await self._operations._load(operation_id, scope)
        if record is None:
            raise ValueError("unknown operation")
        return record

    async def open_operation(self, operation_id: EntityUid, world_uid: EntityUid, kind: OperationKind,
                             preparation_fingerprint: RevisionHex) -> OperationLeaseRef:
        lease = OperationLeaseRef(operation_id=operation_id, world_uid=world_uid, kind=kind,
            preparation_fingerprint=preparation_fingerprint, fence=1)
        async with self._transaction(operation_id) as scope:
            record = await self._operations._load(operation_id, scope)
            if record is None:
                await self._access.insert(scope, PublicationOperationRow(operation_id, world_uid, kind.value, preparation_fingerprint))
                await self._access.insert(scope, PublicationOperationEventRow(runtime_uid(), operation_id, None, 1, "preparing", 1))
                await self._access.insert(scope, ArtifactLeaseEventRow(runtime_uid(), operation_id, None, 1, 1, True))
            else:
                lease = OperationLeaseRef(operation_id=operation_id, world_uid=world_uid, kind=kind,
                    preparation_fingerprint=preparation_fingerprint, fence=record.fence)
                latest = await self._admission(scope, operation_id)
                if latest is None:
                    raise ValueError("operation has no staging lease")
                await self._catalog._lease(scope, lease, writable=latest.admission_open)
        return lease

    async def assert_writable(self, lease: OperationLeaseRef) -> None:
        lease = OperationLeaseRef.model_validate(lease, strict=True)
        async with self._scopes.read_scope() as scope:
            await self._catalog._lease(scope, lease, writable=True)

    async def _admission(self, scope: CommitScope | CommitReadScope, operation_id: EntityUid) -> ArtifactLeaseEventRow | None:
        return await self._access.one_row(scope, ArtifactLeaseEventRow, """SELECT * FROM artifact_lease_events
            WHERE operation_id=? ORDER BY event_seq DESC LIMIT 1""", (operation_id,))

    async def _close(self, scope: CommitScope, lease: OperationLeaseRef) -> None:
        latest = await self._admission(scope, lease.operation_id)
        if latest is None:
            return  # Direct publication has no staging admission.
        await self._catalog._lease(scope, lease, writable=latest.admission_open)
        if latest.admission_open:
            await self._access.insert(scope, replace(latest, event_id=runtime_uid(), predecessor_id=latest.event_id,
                event_seq=latest.event_seq + 1, admission_open=False))

    async def finish_preparation(self, lease: OperationLeaseRef, refs: tuple[ArtifactRef, ...]) -> OperationRecord[R]:
        lease = OperationLeaseRef.model_validate(lease, strict=True)
        refs = TypeAdapter(tuple[ArtifactRef, ...]).validate_python(refs, strict=True)
        async with self._transaction(lease.operation_id) as scope:
            await self._catalog._lease(scope, lease, writable=True)
            if await self._catalog._writers(scope, lease.operation_id):
                raise OperationBusyError("preparation still has writers")
            await self._stage_drain.assert_drained(scope, lease.operation_id)
            record = await self._record(scope, lease.operation_id)
            if len(set(refs)) != len(refs) or set(refs) != set(record.leased_artifacts):
                raise ValueError("prepared refs must match every operation hold exactly once")
            for ref in refs:
                row = await self._catalog._find(scope, ref)
                storage = await self._catalog._storage(scope, row.artifact_id) if row else None
                if storage is None or storage.kind != "sealed":
                    raise ValueError("unsealed prepared artifact")
            await self._close(scope, lease)
            event = await self._operations._event(lease.operation_id, scope)
            await self._access.insert(scope, PublicationOperationEventRow(runtime_uid(), lease.operation_id,
                event.event_id, event.event_seq + 1, "ready", lease.fence))
            return await self._record(scope, lease.operation_id)

    async def recover(self, operation_id: EntityUid) -> OperationRecord[R]:
        operation_id = _UID.validate_python(operation_id, strict=True)
        self._scopes._require_unbound()
        async with self._scopes.commits.read_scope() as scope:
            record = await self._record(scope, operation_id)
            if record.phase in (OperationPhase.APPLYING, OperationPhase.RECOVERY_REQUIRED):
                raise OperationBusyError("publication owner quiescence is unproven")
            return record
