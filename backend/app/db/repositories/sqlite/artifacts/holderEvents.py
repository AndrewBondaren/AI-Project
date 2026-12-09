"""Shared holder event identity and sequence validation in a borrowed scope."""
from dataclasses import replace
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.artifacts.lifecycle.holders import ArtifactHolderKind
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.identity.uid import EntityUid
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow, require_holder_event_kind
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.shared.validation.rowValues import _values, _wire
from app.ids.deterministicIds import runtime_uid
from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind


class SqliteArtifactHolderEvents:
    @staticmethod
    def _key(row: ArtifactHolderEventRow) -> tuple[object, ...]:
        return (row.holder_kind, row.operation_id, row.fence, row.retained_artifact_id,
                row.world_snapshot_id, row.player_snapshot_id, row.pin_id)

    @staticmethod
    async def chain(access: ScopedSqliteAccess, scope: CommitReadScope | CommitScope,
                     artifact_id: EntityUid) -> tuple[ArtifactHolderEventRow, ...]:
        rows = await access.all_rows(scope, ArtifactHolderEventRow,
            "SELECT * FROM artifact_holder_events WHERE artifact_id=? ORDER BY event_seq,event_id", (artifact_id,))
        latest: dict[tuple[object, ...], ArtifactHolderEventRow] = {}
        for row in rows:
            _values(uids=(row.event_id, row.artifact_id), optional_uids=(row.operation_id, row.retained_artifact_id,
                row.world_snapshot_id, row.player_snapshot_id, row.pin_id, row.predecessor_id),
                positives=(row.event_seq,) if row.fence is None else (row.event_seq, row.fence))
            try:
                require_holder_event_kind(row.event_kind)
            except TypeError as error:
                raise PublicationInfrastructureError("invalid artifact holder event kind") from error
            kind = _wire(ArtifactHolderKind, row.holder_kind)
            if kind is ArtifactHolderKind.OPERATION:
                valid = (row.operation_id is not None and row.fence is not None and row.retained_artifact_id is None
                    and row.world_snapshot_id is None and row.player_snapshot_id is None)
            elif kind is ArtifactHolderKind.ARTIFACT:
                valid = (row.retained_artifact_id is not None and row.operation_id is None and row.fence is None
                    and row.world_snapshot_id is None and row.player_snapshot_id is None)
            elif kind is ArtifactHolderKind.SNAPSHOT:
                valid = (row.operation_id is None and row.fence is None and row.retained_artifact_id is None
                    and ((row.world_snapshot_id is None) != (row.player_snapshot_id is None)))
            else:
                valid = row.pin_id is not None and all(value is None for value in (row.operation_id, row.fence,
                    row.retained_artifact_id, row.world_snapshot_id, row.player_snapshot_id))
            valid = valid and ((row.pin_id is not None) == (kind is ArtifactHolderKind.PIN))
            key = SqliteArtifactHolderEvents._key(row)
            previous = latest.get(key)
            if (not valid or row.artifact_id != artifact_id
                    or row.event_seq != (1 if previous is None else previous.event_seq + 1)
                    or row.predecessor_id != (None if previous is None else previous.event_id)
                    or (previous is None and row.event_kind is not ArtifactHolderEventKind.ACQUIRE)
                    or (previous is not None and row.event_kind == previous.event_kind)
                    or (kind is ArtifactHolderKind.SNAPSHOT and row.event_kind is ArtifactHolderEventKind.RELEASE)):
                raise PublicationInfrastructureError("invalid artifact holder chain")
            latest[key] = row
        return tuple(latest.values())

    @staticmethod
    async def append(access: ScopedSqliteAccess, scope: CommitScope,
                      template: ArtifactHolderEventRow, event_kind: ArtifactHolderEventKind) -> None:
        try:
            require_holder_event_kind(template.event_kind)
            require_holder_event_kind(event_kind)
        except TypeError as error:
            raise PublicationInfrastructureError("invalid artifact holder event kind") from error
        latest = await SqliteArtifactHolderEvents.chain(access, scope, template.artifact_id)
        await SqliteArtifactHolderEvents._append_validated(access, scope, template, event_kind, latest)

    @staticmethod
    async def _append_validated(access: ScopedSqliteAccess, scope: CommitScope,
                               template: ArtifactHolderEventRow, event_kind: ArtifactHolderEventKind,
                               latest: tuple[ArtifactHolderEventRow, ...]) -> None:
        try:
            require_holder_event_kind(template.event_kind)
            require_holder_event_kind(event_kind)
        except TypeError as error:
            raise PublicationInfrastructureError("invalid artifact holder event kind") from error
        previous = next((row for row in latest if SqliteArtifactHolderEvents._key(row) == SqliteArtifactHolderEvents._key(template)), None)
        if previous is None and event_kind is ArtifactHolderEventKind.RELEASE:
            return
        if previous is not None and previous.event_kind == event_kind:
            return
        await access.insert(scope, replace(template, event_id=runtime_uid(),
            predecessor_id=None if previous is None else previous.event_id,
            event_seq=1 if previous is None else previous.event_seq + 1, event_kind=event_kind))

    @staticmethod
    async def operation_hold(access: ScopedSqliteAccess, scope: CommitScope,
                              artifact_id: EntityUid, lease: OperationLeaseRef) -> None:
        """Atomic reserve delegates its holder append here, without a second UOW."""
        await SqliteArtifactHolderEvents.append(access, scope, ArtifactHolderEventRow(runtime_uid(), artifact_id,
            ArtifactHolderKind.OPERATION.value, lease.operation_id, lease.fence, None, None, None, None, 1, ArtifactHolderEventKind.ACQUIRE), ArtifactHolderEventKind.ACQUIRE)

