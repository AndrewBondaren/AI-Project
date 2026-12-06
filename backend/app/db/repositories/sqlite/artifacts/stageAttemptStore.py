"""Durable stage facts and live task-bound execution authority."""

import asyncio
import sys
from pydantic import BaseModel
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from collections.abc import AsyncIterator
from app.application.artifacts.storage.artifactCatalog import IArtifactCatalog
from app.application.artifacts.storage.stageAttemptStore import IStageExecutionDrain, StageWriteClaim
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.identity.uid import EntityUid
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore

from app.application.artifacts.errors import ArtifactLiveDrainError, ArtifactLiveDrainUnknown
from app.application.artifacts.lifecycle.leaseErrors import ArtifactLeaseRefused
from app.application.artifacts.staging.stageAttemptErrors import StageBindingRejected, ArtifactStageAdmissionRejected
from app.application.publication.errors import PublicationInfrastructureError, UnknownCommitOutcome
from app.dataModel.artifacts.staging.stageAttempt import (
    StageBinding, StageBeginInput, StageRecoveryInput, StageAttemptPermit, StageAttemptAllowed,
    StageConfirmed, StageRecoveryRefused, StageRecoveryUnresolved, StageBindingConflict,
    ArtifactStageAdmissionFailure, StageAdmissionCode, StageRecoveryRefusalCode, StageRecoveryUnresolvedCode, StageAttemptResult,
)
from app.dataModel.artifacts.references import ArtifactRef, ArtifactKind, ArtifactFormatRegistry
from app.dataModel.registryKey import RegistryKey
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef, StagingReservation
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled
from app.db.models.artifacts.stageAttemptRows import (
    StageBindingRow, StageGenerationRow, StageAcquisitionRow, StageCompletionRow, StageReleaseRow,
)
from app.ids.deterministicIds import runtime_uid


@dataclass(eq=False)
class _Claim:
    permit: StageAttemptPermit
    acquisition: StageAcquisitionRow
    issuer: object
    owner: object
    closing: bool = False


class SqliteStageAttemptStore[R: SnapshotApplyResult[BaseModel]]:
    def __init__(self, scopes: SqliteArtifactScope, operations: SqliteOperationStore[R],
                 catalog: SqliteArtifactCatalog, *, stage_drain: IStageExecutionDrain) -> None:
        if (type(stage_drain) is not SqliteStageExecutionDrain
                or catalog._scopes is not scopes or catalog._operations is not operations
                or operations._access is not scopes.access or stage_drain.access is not scopes.access):
            raise ValueError("stage authority must share the artifact transaction graph")
        self._scopes, self._operations, self._catalog = scopes, operations, catalog
        self._access = scopes.access
        self._drain: IStageExecutionDrain = stage_drain

    def assert_write_binding(self, catalog: IArtifactCatalog, admission: object) -> None:
        if catalog is not self._catalog:
            raise PublicationInfrastructureError("stage writer uses another catalog")
        self._catalog.assert_write_admission(admission)

    def _transaction(self, operation_id: EntityUid) -> AbstractAsyncContextManager[CommitScope]:
        self._scopes._require_unbound()
        return self._scopes.commits.transaction(operation_id)

    async def _facts(self, scope: CommitScope, binding: StageBinding) -> tuple[
        StageBindingRow | None, StageGenerationRow | None, StageAcquisitionRow | None,
        StageCompletionRow | None, StageReleaseRow | None,
    ]:
        key = (binding.lease.operation_id, binding.stage_id)
        # Validate operation history even when returning historical completion.
        await self._operations._load(key[0], scope)
        await self._drain.is_drained(self._access.registry.read_only(scope), key[0])
        b = await self._access.one_row(scope, StageBindingRow,
            "SELECT * FROM artifact_stage_bindings WHERE operation_id=? AND stage_id=?", key)
        if b is not None:
            try:
                registered = StageBinding(stage_id=b.stage_id,
                    lease=OperationLeaseRef(operation_id=b.operation_id, world_uid=b.world_uid,
                        kind=OperationKind(b.operation_kind), preparation_fingerprint=b.preparation_fingerprint,
                        fence=b.operation_fence),
                    artifact=ArtifactRef(kind=ArtifactKind(b.artifact_kind), format_key=RegistryKey[ArtifactFormatRegistry](b.format_key),
                        format_version=b.format_version, content_hash=b.content_hash, nbytes=b.nbytes, row_count=b.row_count))
            except (TypeError, ValueError) as error:
                raise PublicationInfrastructureError("invalid stage binding") from error
            if registered != binding:
                raise StageBindingRejected(StageBindingConflict(requested=binding, registered=registered))
        g = await self._access.one_row(scope, StageGenerationRow,
            "SELECT * FROM artifact_stage_generations WHERE operation_id=? AND stage_id=?", key)
        a = await self._access.one_row(scope, StageAcquisitionRow,
            "SELECT * FROM artifact_stage_acquisitions WHERE operation_id=? AND stage_id=?", key)
        c = await self._access.one_row(scope, StageCompletionRow,
            "SELECT * FROM artifact_stage_completions WHERE operation_id=? AND stage_id=?", key)
        x = await self._access.one_row(scope, StageReleaseRow,
            "SELECT * FROM artifact_stage_releases WHERE operation_id=? AND stage_id=?", key)
        if (b is None) != (g is None) or (g is not None and (g.generation != 1 or g.predecessor_generation is not None)):
            raise PublicationInfrastructureError("invalid stage registration")
        return b, g, a, c, x

    async def _observe(self, request: StageBeginInput | StageRecoveryInput) -> StageAttemptResult:
        binding = request.binding
        async with self._transaction(binding.lease.operation_id) as scope:
            b, g, a, c, x = await self._facts(scope, binding)
            if g is not None and isinstance(request, StageRecoveryInput) and request.generation != g.generation:
                return StageRecoveryRefused(binding=binding, code=StageRecoveryRefusalCode.STALE_STAGE_ATTEMPT, cancelled=None)
            if c is not None:
                return StageConfirmed(binding=binding, completed_generation=c.generation)
            try:
                await self._catalog._lease(scope, binding.lease, writable=True)
            except ArtifactLeaseRefused as error:
                record = await self._operations._load(binding.lease.operation_id, scope)
                if record is not None and isinstance(record.terminal, OperationCancelled):
                    return StageRecoveryRefused(binding=binding, code=StageRecoveryRefusalCode.OPERATION_CANCELLED, cancelled=record.terminal)
                if error.failure.code.value == "FENCE_MISMATCH":
                    code = StageRecoveryRefusalCode.STALE_OPERATION_FENCE
                elif error.failure.code.value in ("ADMISSION_CLOSED", "PHASE_NOT_WRITABLE"):
                    code = StageRecoveryRefusalCode.ADMISSION_CLOSED
                else:
                    raise
                return StageRecoveryRefused(binding=binding, code=code, cancelled=None)
            if b is None:
                if isinstance(request, StageRecoveryInput):
                    return StageRecoveryUnresolved(binding=binding, code=StageRecoveryUnresolvedCode.STAGE_UNTRACKED)
                lease, ref = binding.lease, binding.artifact
                await self._access.insert(scope, StageBindingRow(lease.operation_id, binding.stage_id, lease.world_uid,
                    lease.kind.value, lease.preparation_fingerprint, lease.fence, ref.kind.value, str(ref.format_key),
                    ref.format_version, ref.content_hash, ref.nbytes, ref.row_count))
                await self._access.insert(scope, StageGenerationRow(lease.operation_id, binding.stage_id, 1, None))
            if a is not None:
                code = StageRecoveryUnresolvedCode.ATTEMPT_NOT_QUIESCENT if x is None else StageRecoveryUnresolvedCode.INSUFFICIENT_EVIDENCE
                return StageRecoveryUnresolved(binding=binding, code=code)
            return StageAttemptAllowed(permit=StageAttemptPermit(binding=binding, generation=1))

    async def begin(self, request: StageBeginInput) -> StageAttemptResult:
        return await self._observe(StageBeginInput.model_validate(request, strict=True))

    async def recover(self, request: StageRecoveryInput) -> StageAttemptResult:
        return await self._observe(StageRecoveryInput.model_validate(request, strict=True))

    async def _acquire(self, permit: StageAttemptPermit, claim_id: EntityUid) -> _Claim:
        binding = permit.binding
        async with self._transaction(binding.lease.operation_id) as scope:
            b, g, a, c, x = await self._facts(scope, binding)
            await self._catalog._lease(scope, binding.lease, writable=True)
            code = (StageAdmissionCode.PERMIT_UNREGISTERED if b is None else
                    StageAdmissionCode.GENERATION_STALE if g is None or permit.generation != g.generation else
                    StageAdmissionCode.GENERATION_COMPLETED if c is not None else
                    StageAdmissionCode.GENERATION_STALE if x is not None else
                    StageAdmissionCode.GENERATION_ACTIVE if a is not None else None)
            if code is not None:
                raise ArtifactStageAdmissionRejected(ArtifactStageAdmissionFailure(permit=permit, code=code))
            acquisition = StageAcquisitionRow(binding.lease.operation_id, binding.stage_id, permit.generation, claim_id)
            await self._access.insert(scope, acquisition)
        return _Claim(permit, acquisition, self, asyncio.current_task())

    def _begin_cleanup(self, claim: StageWriteClaim) -> StageAcquisitionRow:
        if not isinstance(claim, _Claim) or claim.issuer is not self or claim.owner is not asyncio.current_task() or claim.closing:
            raise PublicationInfrastructureError("foreign or closed stage execution")
        claim.closing = True
        return claim.acquisition

    async def _release_acquired(self, acquisition: StageAcquisitionRow) -> None:
        async with self._transaction(acquisition.operation_id) as scope:
            values = (acquisition.operation_id, acquisition.stage_id, acquisition.generation)
            actual = await self._access.one_row(scope, StageAcquisitionRow,
                "SELECT * FROM artifact_stage_acquisitions WHERE operation_id=? AND stage_id=? AND generation=?", values)
            if actual != acquisition:
                raise PublicationInfrastructureError("stage acquisition changed")
            release = await self._access.one_row(scope, StageReleaseRow,
                "SELECT * FROM artifact_stage_releases WHERE operation_id=? AND stage_id=? AND generation=?", values)
            expected = StageReleaseRow(*values, acquisition.claim_id)
            if release is None:
                await self._access.insert(scope, expected)
            elif release != expected:
                raise PublicationInfrastructureError("stage release mismatch")

    async def _drain_release(self, claim: StageWriteClaim) -> None:
        row = self._begin_cleanup(claim)
        task = asyncio.create_task(self._release_acquired(row))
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
            cancelled = True
            try:
                async with self._scopes.read_scope() as scope:
                    x = await self._access.one_row(scope, StageReleaseRow,
                        "SELECT * FROM artifact_stage_releases WHERE operation_id=? AND stage_id=? AND generation=?",
                        (row.operation_id, row.stage_id, row.generation))
            except UnknownCommitOutcome as lookup:
                raise ArtifactLiveDrainUnknown("stage release lookup unknown") from lookup
            except (Exception, asyncio.CancelledError) as lookup:
                raise ArtifactLiveDrainError("stage release lookup unconfirmed") from lookup
            if x != StageReleaseRow(row.operation_id, row.stage_id, row.generation, row.claim_id):
                raise ArtifactLiveDrainError("stage release not confirmed") from error
        except UnknownCommitOutcome as error:
            raise ArtifactLiveDrainUnknown("stage release unknown") from error
        except Exception as error:
            raise ArtifactLiveDrainError("stage release failed") from error
        if cancelled:
            raise asyncio.CancelledError

    @asynccontextmanager
    async def claim_stage(self, permit: StageAttemptPermit) -> AsyncIterator[StageWriteClaim]:
        permit = StageAttemptPermit.model_validate(permit, strict=True)
        claim_id = runtime_uid()
        try:
            claim = await self._acquire(permit, claim_id)
        except asyncio.CancelledError:
            try:
                async with self._scopes.read_scope() as scope:
                    row = await self._access.one_row(scope, StageAcquisitionRow,
                        "SELECT * FROM artifact_stage_acquisitions WHERE claim_id=?", (claim_id,))
            except UnknownCommitOutcome as error:
                raise ArtifactLiveDrainUnknown("stage acquisition lookup unknown") from error
            except (Exception, asyncio.CancelledError) as error:
                raise ArtifactLiveDrainError("stage acquisition lookup unconfirmed") from error
            if row is not None:
                await self._drain_release(_Claim(permit, row, self, asyncio.current_task()))
            raise
        try:
            yield claim
        except (ArtifactLiveDrainError, ArtifactLiveDrainUnknown):
            self._begin_cleanup(claim)
            raise
        finally:
            if not claim.closing:
                body = sys.exception()
                try:
                    await self._drain_release(claim)
                except asyncio.CancelledError as cleanup:
                    # _drain_release delivers cancellation only after confirmed X.
                    if isinstance(body, UnknownCommitOutcome):
                        raise body from cleanup
                    raise
                except Exception as cleanup:
                    if isinstance(body, UnknownCommitOutcome):
                        raise ArtifactLiveDrainUnknown("body unknown; cleanup did not return normally") from cleanup
                    raise

    async def seal_stage(self, claim: StageWriteClaim, reservation: StagingReservation) -> ArtifactRef:
        if not isinstance(claim, _Claim) or claim.issuer is not self or claim.owner is not asyncio.current_task() or claim.closing:
            raise PublicationInfrastructureError("foreign or closed stage execution")
        binding = claim.permit.binding
        if reservation.lease != binding.lease or reservation.ref != binding.artifact:
            raise PublicationInfrastructureError("reservation differs from stage binding")
        async with self._transaction(binding.lease.operation_id) as scope:
            _, _, a, c, x = await self._facts(scope, binding)
            if a is None or a != claim.acquisition or c is not None or x is not None:
                raise PublicationInfrastructureError("stage execution is not sealable")
            ref = await self._catalog.seal_in_scope(scope, reservation)
            await self._access.insert(scope, StageCompletionRow(a.operation_id, a.stage_id, a.generation,
                a.claim_id, reservation.artifact_id))
        return ref
