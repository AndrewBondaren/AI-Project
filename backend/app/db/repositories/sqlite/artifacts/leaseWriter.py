"""Local writer acquisition and shielded release with cancellation/unknown precedence."""
import asyncio
import sys
from contextlib import asynccontextmanager
from dataclasses import replace


from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError
from app.application.publication.errors import UnknownCommitOutcome
from app.application.artifacts.errors import ArtifactLiveDrainError, ArtifactLiveDrainUnknown
from app.dataModel.artifacts.lifecycle.lease import StagingReservation
from app.dataModel.identity.uid import EntityUid
from app.db.models.artifacts.leaseRows import ArtifactWriterClaimRow
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.ids.deterministicIds import runtime_uid
from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents



from app.application.worldSnapshot.contracts.commitScope import CommitScope
from contextlib import AbstractAsyncContextManager
from collections.abc import AsyncGenerator

class SqliteArtifactWriter:
    def __init__(self, scopes: SqliteArtifactScope, catalog: SqliteArtifactCatalog) -> None:
        self._scopes = scopes
        self._catalog = catalog
        self._access = scopes.access

    def _transaction(self, operation_id: EntityUid) -> AbstractAsyncContextManager[CommitScope]:
        self._scopes._require_unbound()
        return self._scopes.commits.transaction(operation_id)

    async def _release(self, claim: ArtifactWriterClaimRow, allow_rollback: bool) -> None:
        async with self._transaction(claim.operation_id) as scope:
            active = await self._catalog._writers(scope, claim.operation_id, claim.artifact_id)
            if claim not in active and not allow_rollback:
                raise PublicationInfrastructureError("writer lost its acquired claim")
            if claim in active:
                await self._access.insert(scope, replace(claim, event_id=runtime_uid(), predecessor_id=claim.event_id,
                    event_seq=claim.event_seq + 1, event_kind="release"))

    async def _cleanup(self, claim: ArtifactWriterClaimRow, *, allow_rollback: bool = False) -> None:
        task = asyncio.create_task(self._release(claim, allow_rollback))
        cancelled = False
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                cancelled = True
            except Exception:
                break
        try:
            task.result()
        except asyncio.CancelledError as error:
            try:
                async with self._scopes.read_scope() as scope:
                    await self._catalog._writers(scope, claim.operation_id, claim.artifact_id)
                    released = await self._access.one_row(scope, ArtifactWriterClaimRow,
                        "SELECT * FROM artifact_writer_claims WHERE predecessor_id=? AND event_kind='release'",
                        (claim.event_id,))
                    if released is None or (released.artifact_id, released.operation_id, released.fence,
                            released.event_seq) != (claim.artifact_id, claim.operation_id, claim.fence,
                                                   claim.event_seq + 1):
                        raise ArtifactLiveDrainError("local writer release is unconfirmed") from error
            except UnknownCommitOutcome as lookup_error:
                raise ArtifactLiveDrainUnknown("local writer release lookup is unknown") from lookup_error
            except asyncio.CancelledError as lookup_error:
                raise ArtifactLiveDrainError("local writer release lookup was cancelled") from lookup_error
            except ArtifactLiveDrainError:
                raise
            except Exception as lookup_error:
                raise ArtifactLiveDrainError("local writer release lookup failed") from lookup_error
            cancelled = True
        except UnknownCommitOutcome as error:
            raise ArtifactLiveDrainUnknown("local writer release outcome is unknown") from error
        except Exception as error:
            raise ArtifactLiveDrainError("local writer cleanup failed") from error
        if cancelled:
            raise asyncio.CancelledError

    @asynccontextmanager
    async def writer(self, reservation: StagingReservation) -> AsyncGenerator[None, None]:
        reservation = StagingReservation.model_validate(reservation, strict=True)
        lease = reservation.lease
        claim = None
        try:
            async with self._transaction(lease.operation_id) as scope:
                await self._catalog._lease(scope, lease, writable=True)
                if await self._catalog._by_id(scope, reservation.artifact_id) != reservation.ref:
                    raise ValueError("reservation identity mismatch")
                holds = await SqliteArtifactHolderEvents.chain(self._access, scope, reservation.artifact_id)
                if not any(h.operation_id == lease.operation_id and h.fence == lease.fence and h.event_kind is ArtifactHolderEventKind.ACQUIRE for h in holds):
                    raise ValueError("reservation is not held")
                if await self._catalog._writers(scope, lease.operation_id, reservation.artifact_id):
                    raise OperationBusyError("reservation already has a writer")
                previous = await self._access.one_row(scope, ArtifactWriterClaimRow, """SELECT * FROM artifact_writer_claims
                    WHERE artifact_id=? AND operation_id=? AND fence=? ORDER BY event_seq DESC LIMIT 1""",
                    (reservation.artifact_id, lease.operation_id, lease.fence))
                claim = ArtifactWriterClaimRow(runtime_uid(), reservation.artifact_id, lease.operation_id, lease.fence,
                    previous.event_id if previous else None, previous.event_seq + 1 if previous else 1, "acquire")
                await self._access.insert(scope, claim)
        except UnknownCommitOutcome as error:
            raise ArtifactLiveDrainUnknown("local writer acquisition outcome is unknown") from error
        except asyncio.CancelledError:
            # The coordinator can confirm COMMIT and still deliver cancellation.
            if claim is not None:
                await self._cleanup(claim, allow_rollback=True)
            raise
        try:
            yield
        finally:
            body_error = sys.exception()
            try:
                await self._cleanup(claim)
            except asyncio.CancelledError as error:
                if isinstance(body_error, UnknownCommitOutcome):
                    raise body_error from error
                raise
            except ArtifactLiveDrainError as error:
                if isinstance(body_error, UnknownCommitOutcome):
                    raise ArtifactLiveDrainUnknown("unknown body outcome and failed local cleanup") from error
                raise
