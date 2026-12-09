"""Typed live-set and atomic holder handoff; never owns a publication commit."""

from sqlite3 import Error as SqliteError
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, NoReturn
from pydantic import TypeAdapter
from app.application.artifacts.storage.artifactCatalog import IArtifactCatalog
if TYPE_CHECKING:
    from app.application.artifacts.staging.artifactStageWriter import IArtifactWriteAdmission

from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError
from app.application.artifacts.verificationErrors import ArtifactVerificationUnavailable
from app.dataModel.artifacts.verification import ArtifactVerificationCode, ArtifactVerificationFailure
from app.dataModel.artifacts.lifecycle.gc import ArtifactStorageEventKind
from app.db.models.artifacts.catalogRows import ArtifactCatalogRow
from app.application.artifacts.lifecycle.leaseErrors import ArtifactLeaseRefused
from app.application.artifacts.storage.stageAttemptStore import IStageExecutionDrain
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.application.worldSnapshot.validation.retentionClosure import retention_closure
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.holders import (
    ArtifactHolderRef, ArtifactHolderKind, OperationHolder, ArtifactRetentionHolder, SnapshotHolder, PinHolder,
)
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationPhase
from app.dataModel.identity.uid import EntityUid
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef, WorldSnapshotRef
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents
from app.db.repositories.sqlite.artifacts.holderOwners import hydrate_holder
from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore
from app.db.repositories.sqlite.snapshotCore.history.snapshotHistoryStore import SqliteSnapshotHistoryStore
from app.ids.deterministicIds import runtime_uid
from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind


class SqliteArtifactHolders:
    """SQLite holder adapter; handoff is one atomic storage operation.

    Keep holder SQL, owner validation and hold transfer here. The caller owns
    publication order and the borrowed transaction; do not add snapshot
    creation, domain apply, materialization, backend IO or lease lifecycle.
    4C3-B review gate: audit metadata/catalog dependencies for orchestration
    creep; passing tests alone does not close this gate.
    """

    def __init__(self, scopes: SqliteArtifactScope, operations: SqliteOperationStore,
                 artifacts: SqliteOperationArtifacts, history: SqliteSnapshotHistoryStore,
                 *, stage_drain: IStageExecutionDrain) -> None:
        if type(stage_drain) is not SqliteStageExecutionDrain or stage_drain.access is not scopes.access:
            raise ValueError("holder full-stage drain must share access")
        self._stage_drain: IStageExecutionDrain = stage_drain
        self._catalog = SqliteArtifactCatalog(scopes, operations, artifacts,
                                              writer_claims=operations.writer_claims)
        if history._commits is not scopes.commits or history._access is not scopes.access:
            raise ValueError("holder/history must share coordinator and access")
        self._scopes, self._operations, self._artifacts, self._history = scopes, operations, artifacts, history
        self._access = scopes.access

    def assert_publication_binding(self, catalog: IArtifactCatalog, admission: "IArtifactWriteAdmission") -> None:
        if not isinstance(catalog, SqliteArtifactCatalog):
            raise PublicationInfrastructureError("publication requires SQLite artifact catalog")
        catalog.assert_write_admission(admission)
        if not all((
            catalog._scopes is self._scopes,
            catalog._operations is self._operations,
            catalog._artifacts is self._artifacts,
            catalog._access is self._access,
            self._catalog._scopes is self._scopes,
            self._catalog._operations is self._operations,
            self._catalog._artifacts is self._artifacts,
            self._catalog._access is self._access,
            self._history._commits is self._scopes.commits,
            self._history._access is self._access,
            self._access.registry is self._scopes.commits.registry,
        )):
            raise PublicationInfrastructureError("publication holders use another storage graph")

    @asynccontextmanager
    async def protect_for_publication(self, ref: ArtifactRef, lease: OperationLeaseRef) -> AsyncIterator[OperationHolder | SnapshotHolder]:
        ref = ArtifactRef.model_validate(ref, strict=True)
        lease = OperationLeaseRef.model_validate(lease, strict=True)
        requested = OperationHolder(lease=lease)

        def unavailable(code: ArtifactVerificationCode) -> NoReturn:
            raise ArtifactVerificationUnavailable(ArtifactVerificationFailure(ref=ref, holder=requested, code=code))

        async with self._catalog.guard(ref):
            async with self._scopes.transaction(lease.operation_id) as scope:
                phase = await self._catalog._lease(scope, lease, writable=False)
                if phase is not OperationPhase.APPLYING:
                    raise PublicationInfrastructureError("publication protection requires a claimed operation")
                artifact = await self._catalog._find(scope, ref)
                storage = None if artifact is None else await self._catalog._storage(scope, artifact.artifact_id)
                if artifact is None or storage is None or storage.kind != ArtifactStorageEventKind.SEALED.value:
                    unavailable(ArtifactVerificationCode.NOT_SEALED)
                rows = await SqliteArtifactHolderEvents.chain(self._access, scope, artifact.artifact_id)
                live: list[ArtifactHolderRef] = []
                for row in rows:
                    if row.holder_kind == ArtifactHolderKind.OPERATION.value and row.operation_id == lease.operation_id:
                        if row.fence is None or row.fence > lease.fence:
                            raise PublicationInfrastructureError("invalid historical holder fence")
                        holder: ArtifactHolderRef = OperationHolder(lease=OperationLeaseRef(
                            operation_id=lease.operation_id, world_uid=lease.world_uid, kind=lease.kind,
                            preparation_fingerprint=lease.preparation_fingerprint, fence=row.fence))
                    elif row.holder_kind == ArtifactHolderKind.ARTIFACT.value:
                        owner = artifact if row.retained_artifact_id == artifact.artifact_id else await self._access.one_row(
                            scope, ArtifactCatalogRow, "SELECT * FROM artifact_catalog WHERE artifact_id=?", (row.retained_artifact_id,))
                        if owner is None or owner.artifact_id != row.retained_artifact_id:
                            raise PublicationInfrastructureError("missing or mismatched retention owner")
                        owner_ref = ref if owner is artifact else self._catalog._descriptor(owner)
                        holder = ArtifactRetentionHolder(artifact=owner_ref)
                        if row.event_kind is ArtifactHolderEventKind.ACQUIRE:
                            owner_storage = storage if owner is artifact else await self._catalog._storage(scope, owner.artifact_id)
                            if owner_storage is None or owner_storage.kind != ArtifactStorageEventKind.SEALED.value:
                                raise PublicationInfrastructureError("retention owner must be sealed")
                    else:
                        holder = await self._hydrate(scope, row)
                    if row.event_kind is ArtifactHolderEventKind.ACQUIRE:
                        live.append(holder)
                selected: OperationHolder | SnapshotHolder = requested
                if requested not in live:
                    snapshot = next((holder for holder in live if isinstance(holder, SnapshotHolder)), None)
                    if snapshot is not None:
                        selected = snapshot
                    elif live:
                        template = await self._template(scope, artifact.artifact_id, requested)
                        await SqliteArtifactHolderEvents._append_validated(
                            self._access, scope, template, ArtifactHolderEventKind.ACQUIRE, rows)
                    else:
                        unavailable(ArtifactVerificationCode.NOT_HELD)
                yield selected

    async def _hydrate(self, scope: CommitReadScope | CommitScope, row: ArtifactHolderEventRow) -> ArtifactHolderRef:
        return await hydrate_holder(scope, row, self._operations, self._catalog, self._history)

    async def _template(self, scope: CommitReadScope | CommitScope,
                        artifact_id: EntityUid, holder: ArtifactHolderRef) -> ArtifactHolderEventRow:
        op, fence, retained, world, player = None, None, None, None, None
        if isinstance(holder, OperationHolder):
            op, fence = holder.lease.operation_id, holder.lease.fence
        elif isinstance(holder, ArtifactRetentionHolder):
            owner = await self._catalog._find(scope, holder.artifact)
            if owner is None:
                raise ValueError("unknown retention owner")
            retained = owner.artifact_id
        elif isinstance(holder, PinHolder):
            return ArtifactHolderEventRow(runtime_uid(), artifact_id, holder.kind.value, None, None, None,
                None, None, None, 1, ArtifactHolderEventKind.ACQUIRE, holder.pin_id)
        elif isinstance(holder.snapshot, WorldSnapshotRef):
            world = holder.snapshot.snapshot_id
        else:
            player = holder.snapshot.snapshot_id
        return ArtifactHolderEventRow(runtime_uid(), artifact_id, holder.kind.value, op, fence,
            retained, world, player, None, 1, ArtifactHolderEventKind.ACQUIRE)

    async def _current(self, scope: CommitReadScope | CommitScope, lease: OperationLeaseRef) -> None:
        try:
            record = await self._operations._load(lease.operation_id, scope)
        except (ValueError, TypeError) as error:
            raise PublicationInfrastructureError("invalid persisted holder operation") from error
        if record is None or OperationLeaseRef(operation_id=record.operation_id, world_uid=record.world_uid,
                kind=record.kind, preparation_fingerprint=record.preparation_fingerprint, fence=record.fence) != lease:
            raise ValueError("missing or stale operation holder lease")

    async def _holders(self, scope: CommitReadScope | CommitScope, ref: ArtifactRef) -> tuple[ArtifactHolderRef, ...]:
        artifact = await self._catalog._find(scope, ref)
        if artifact is None:
            return ()
        rows = await SqliteArtifactHolderEvents.chain(self._access, scope, artifact.artifact_id)
        result = []
        for row in rows:
            holder = await self._hydrate(scope, row)
            if row.event_kind is ArtifactHolderEventKind.ACQUIRE:
                result.append(holder)
        return tuple(result)

    async def read_operation_held(self, scope: CommitScope, lease: OperationLeaseRef) -> tuple[ArtifactRef, ...]:
        lease = OperationLeaseRef.model_validate(lease, strict=True)
        async with self._scopes.bind(scope):
            if self._scopes.commits.registry.operation_id(scope) != lease.operation_id:
                raise PublicationInfrastructureError("held lookup scope operation mismatch")
            try:
                await self._catalog._lease(scope, lease, writable=False)
                record = await self._operations._load(lease.operation_id, scope)
                if record is None or record.phase is not OperationPhase.APPLYING:
                    raise PublicationInfrastructureError("held lookup requires a claimed publication operation")
                events = await self._access.all_rows(scope, ArtifactHolderEventRow,
                    "SELECT * FROM artifact_holder_events WHERE operation_id=?", (lease.operation_id,))
                held: set[ArtifactRef] = set()
                owner = OperationHolder(lease=lease)
                for artifact_id in dict.fromkeys(event.artifact_id for event in events):
                    ref = await self._catalog._by_id(scope, artifact_id)
                    if owner in await self._holders(scope, ref):
                        held.add(ref)
                return tuple(sorted(held, key=lambda ref: (
                    ref.kind.value, ref.format_key, ref.format_version, ref.content_hash)))
            except (ArtifactLeaseRefused, SqliteError, ValueError, TypeError) as error:
                raise PublicationInfrastructureError("could not read exact operation holds") from error

    async def holders(self, ref: ArtifactRef) -> tuple[ArtifactHolderRef, ...]:
        ref = ArtifactRef.model_validate(ref, strict=True)
        async with self._scopes.read_scope() as scope:
            return await self._holders(scope, ref)

    async def is_held(self, ref: ArtifactRef, holder: ArtifactHolderRef) -> bool:
        holder = TypeAdapter(ArtifactHolderRef).validate_python(holder, strict=True)
        return holder in await self.holders(ref)

    async def acquire(self, ref: ArtifactRef, holder: ArtifactHolderRef) -> None:
        ref = ArtifactRef.model_validate(ref, strict=True)
        holder = TypeAdapter(ArtifactHolderRef).validate_python(holder, strict=True)
        async with self._scopes.transaction(holder.lease.operation_id if isinstance(holder, OperationHolder) else runtime_uid()) as scope:
            artifact = await self._catalog._find(scope, ref)
            if artifact is None:
                raise ValueError("unknown held artifact")
            if isinstance(holder, OperationHolder):
                await self._current(scope, holder.lease)
                record = await self._operations._load(holder.lease.operation_id, scope)
                if record is None or record.phase is OperationPhase.TERMINAL:
                    raise ValueError("closed operation holder")
            else:
                if not await self._catalog.is_sealed(ref):
                    raise ValueError("published/retention hold requires sealed content")
                if isinstance(holder, ArtifactRetentionHolder):
                    if not await self._catalog.is_sealed(holder.artifact):
                        raise ValueError("retention owner must be sealed")
                elif isinstance(holder, SnapshotHolder):
                    actual = await self._history.resolve_ref(holder.snapshot.snapshot_id, holder.snapshot.kind, scope=scope.read_scope)
                    if actual != holder.snapshot:
                        raise ValueError("snapshot holder identity mismatch")
            await SqliteArtifactHolderEvents.append(self._access, scope, await self._template(scope, artifact.artifact_id, holder), ArtifactHolderEventKind.ACQUIRE)

    async def _release_pin(self, scope: CommitScope, artifact_id: EntityUid, holder: PinHolder) -> None:
        template = await self._template(scope, artifact_id, holder)
        await SqliteArtifactHolderEvents.append(self._access, scope, template, ArtifactHolderEventKind.RELEASE)

    async def _release_validated(self, scope: CommitScope, ref: ArtifactRef, holder: OperationHolder) -> None:
        artifact = await self._catalog._find(scope, ref)
        if artifact is None:
            raise ValueError("unknown held artifact")
        await SqliteArtifactHolderEvents.append(self._access, scope,
            await self._template(scope, artifact.artifact_id, holder), ArtifactHolderEventKind.RELEASE)

    async def release(self, ref: ArtifactRef, holder: ArtifactHolderRef) -> None:
        ref = ArtifactRef.model_validate(ref, strict=True)
        holder = TypeAdapter(ArtifactHolderRef).validate_python(holder, strict=True)
        if isinstance(holder, (SnapshotHolder, PinHolder)):
            raise ValueError("published history holds cannot be released")
        async with self._scopes.transaction(holder.lease.operation_id if isinstance(holder, OperationHolder) else runtime_uid()) as scope:
            artifact = await self._catalog._find(scope, ref)
            if artifact is None:
                raise ValueError("unknown held artifact")
            if isinstance(holder, OperationHolder):
                phase = await self._catalog._lease(scope, holder.lease, writable=False)
                if phase in (OperationPhase.APPLYING, OperationPhase.RECOVERY_REQUIRED):
                    raise OperationBusyError("publication owner quiescence is unproven")
                if await self._catalog._writers(scope, operation_id=holder.lease.operation_id):
                    raise ValueError("operation writers must drain before release")
                await self._stage_drain.assert_drained(scope, holder.lease.operation_id)
            await SqliteArtifactHolderEvents.append(self._access, scope, await self._template(scope, artifact.artifact_id, holder), ArtifactHolderEventKind.RELEASE)

    async def handoff(self, scope: CommitScope, lease: OperationLeaseRef,
                      snapshots: tuple[SnapshotRef, ...], retained_refs: tuple[ArtifactRef, ...]) -> None:
        lease = OperationLeaseRef.model_validate(lease, strict=True)
        snapshots = TypeAdapter(tuple[SnapshotRef, ...]).validate_python(snapshots, strict=True)
        retained_refs = TypeAdapter(tuple[ArtifactRef, ...]).validate_python(retained_refs, strict=True)
        if len(set(snapshots)) != len(snapshots) or len(set(retained_refs)) != len(retained_refs):
            raise ValueError("duplicate handoff refs")
        async with self._scopes.bind(scope):
            if self._scopes.commits.registry.operation_id(scope) != lease.operation_id:
                raise ValueError("handoff scope operation mismatch")
            await self._catalog._lease(scope, lease, writable=False)
            record = await self._operations._load(lease.operation_id, scope)
            if record is None or record.phase is not OperationPhase.APPLYING:
                raise ValueError("handoff requires a claimed publication operation")
            if await self._catalog._writers(scope, operation_id=lease.operation_id):
                raise ValueError("handoff requires drained writers")
            await self._stage_drain.assert_drained(scope, lease.operation_id)
            planned: dict[ArtifactRef, list[SnapshotHolder]] = {}
            for snapshot in snapshots:
                metadata = await self._history.read(snapshot, scope=scope.read_scope)
                if metadata is None or metadata.operation_id != lease.operation_id:
                    raise ValueError("handoff snapshot is not owned by operation")
                if isinstance(snapshot, WorldSnapshotRef) and snapshot.world_uid != lease.world_uid:
                    raise ValueError("handoff snapshot world mismatch")
                for ref in retention_closure(metadata):
                    planned.setdefault(ref, []).append(SnapshotHolder(snapshot=snapshot))
            # The caller may catch a refusal and commit the borrowed scope.
            # Validate every destination, including metadata-only refs, before
            # the first append; acquire must not discover a late corrupt chain.
            operation_holder = OperationHolder(lease=lease)
            checked_holders: dict[ArtifactRef, tuple[ArtifactHolderRef, ...]] = {}
            for ref in dict.fromkeys((*planned, *retained_refs)):
                if not await self._catalog.is_sealed(ref):
                    raise ValueError("handoff requires sealed refs")
                checked_holders[ref] = await self._holders(scope, ref)
            for ref in retained_refs:
                held = checked_holders[ref]
                retention = [h for h in held if isinstance(h, ArtifactRetentionHolder)]
                for h in retention:
                    if not await self._catalog.is_sealed(h.artifact):
                        raise ValueError("retention owner must be sealed")
                if not planned.get(ref) and not retention:
                    raise ValueError("transferred ref has no published/retention owner")
                if operation_holder not in held:
                    artifact = await self._catalog._find(scope, ref)
                    rows = () if artifact is None else await SqliteArtifactHolderEvents.chain(self._access, scope, artifact.artifact_id)
                    released = any(h.operation_id == lease.operation_id and h.fence == lease.fence
                        and h.event_kind is ArtifactHolderEventKind.RELEASE for h in rows)
                    if not released or not (retention or any(h in held for h in planned.get(ref, []))):
                        raise ValueError("missing operation hold or previous handoff")
            for ref, snapshot_holders in planned.items():
                for holder in snapshot_holders:
                    await self.acquire(ref, holder)
            for ref in retained_refs:
                await self._release_validated(scope, ref, operation_holder)
