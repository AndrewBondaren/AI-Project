"""Scoped read-only validation of existing local writer chains."""

from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.identity.uid import EntityUid
from app.db.models.artifacts.leaseRows import ArtifactWriterClaimRow
from app.db.repositories.sqlite.shared.validation.rowValues import _values
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess


class SqliteArtifactWriterClaims:
    def __init__(self, access: ScopedSqliteAccess) -> None:
        self._access = access

    @property
    def access(self) -> ScopedSqliteAccess:
        return self._access

    async def read_active(self, scope: CommitReadScope | CommitScope,
                          operation_id: EntityUid | None = None,
                          artifact_id: EntityUid | None = None) -> tuple[ArtifactWriterClaimRow, ...]:
        rows = await self._access.all_rows(scope, ArtifactWriterClaimRow, """SELECT * FROM artifact_writer_claims
            WHERE (? IS NULL OR operation_id=?) AND (? IS NULL OR artifact_id=?)
            ORDER BY artifact_id,operation_id,fence,event_seq""", (operation_id, operation_id, artifact_id, artifact_id))
        latest: dict[tuple[str, str, int], ArtifactWriterClaimRow] = {}
        for row in rows:
            _values(uids=(row.event_id, row.artifact_id, row.operation_id),
                optional_uids=(row.predecessor_id,), positives=(row.event_seq, row.fence))
            key = (row.artifact_id, row.operation_id, row.fence)
            previous = latest.get(key)
            if (row.event_kind not in ("acquire", "release")
                    or row.event_seq != (1 if previous is None else previous.event_seq + 1)
                    or row.predecessor_id != (None if previous is None else previous.event_id)
                    or (previous is None and row.event_kind != "acquire")
                    or (previous is not None and row.event_kind == previous.event_kind)):
                raise PublicationInfrastructureError("invalid writer claim chain")
            latest[key] = row
        return tuple(row for row in latest.values() if row.event_kind == "acquire")
