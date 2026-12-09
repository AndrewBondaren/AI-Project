"""Resolve persisted holder owners inside the caller's existing scope."""

from pydantic import BaseModel
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.artifacts.lifecycle.holders import (
    ArtifactHolderRef, ArtifactHolderKind, OperationHolder, ArtifactRetentionHolder, SnapshotHolder, PinHolder,
)
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.worldSnapshot.identity.refs import SnapshotChainKind
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore
from app.db.repositories.sqlite.snapshotCore.history.snapshotHistoryStore import SqliteSnapshotHistoryStore


async def hydrate_holder[R: SnapshotApplyResult[BaseModel]](
    scope: CommitReadScope | CommitScope, row: ArtifactHolderEventRow,
    operations: SqliteOperationStore[R], catalog: SqliteArtifactCatalog,
    history: SqliteSnapshotHistoryStore,
) -> ArtifactHolderRef:
    if row.holder_kind == ArtifactHolderKind.OPERATION.value:
        if row.operation_id is None:
            raise PublicationInfrastructureError("missing operation holder owner")
        try:
            record = await operations._load(row.operation_id, scope)
        except (ValueError, TypeError) as error:
            raise PublicationInfrastructureError("invalid persisted holder operation") from error
        if record is None or row.fence is None or row.fence > record.fence:
            raise PublicationInfrastructureError("missing operation holder owner or invalid historical fence")
        return OperationHolder(lease=OperationLeaseRef(operation_id=record.operation_id, world_uid=record.world_uid,
            kind=record.kind, preparation_fingerprint=record.preparation_fingerprint, fence=row.fence))
    if row.holder_kind == ArtifactHolderKind.ARTIFACT.value:
        if row.retained_artifact_id is None:
            raise PublicationInfrastructureError("missing retention owner")
        return ArtifactRetentionHolder(artifact=await catalog._by_id(scope, row.retained_artifact_id))
    if row.pin_id is not None:
        return PinHolder(pin_id=row.pin_id)
    snapshot_id = row.world_snapshot_id if row.world_snapshot_id is not None else row.player_snapshot_id
    if snapshot_id is None:
        raise PublicationInfrastructureError("missing snapshot holder owner")
    ref = await history.resolve_ref(snapshot_id,
        SnapshotChainKind.WORLD if row.world_snapshot_id is not None else SnapshotChainKind.PLAYER,
        scope=scope.read_scope if isinstance(scope, CommitScope) else scope)
    if ref is None:
        raise PublicationInfrastructureError("missing snapshot holder owner")
    return SnapshotHolder(snapshot=ref)
