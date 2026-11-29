"""Operation-wide full execution predicate; no lifecycle policy or commit."""

from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.identity.uid import EntityUid
from app.dataModel.artifacts.references import ArtifactRef, ArtifactKind, ArtifactFormatRegistry
from app.dataModel.registryKey import RegistryKey
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.db.models.artifacts.stageAttemptRows import StageBindingRow, StageGenerationRow, StageCompletionRow
from app.db.models.artifacts.stageAttemptRows import StageAcquisitionRow, StageReleaseRow
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.shared.validation.rowValues import _UID, _values


class SqliteStageExecutionDrain:
    def __init__(self, access: ScopedSqliteAccess) -> None:
        self._access = access

    @property
    def access(self) -> ScopedSqliteAccess:
        return self._access

    async def is_drained(self, scope: CommitReadScope, operation_id: EntityUid) -> bool:
        operation_id = _UID.validate_python(operation_id, strict=True)
        bindings = await self._access.all_rows(scope, StageBindingRow,
            "SELECT * FROM artifact_stage_bindings WHERE operation_id=?", (operation_id,))
        generations = await self._access.all_rows(scope, StageGenerationRow,
            "SELECT * FROM artifact_stage_generations WHERE operation_id=?", (operation_id,))
        binding_keys = {(b.operation_id, b.stage_id) for b in bindings}
        generation_keys = set()
        for generation in generations:
            _values(uids=(generation.operation_id, generation.stage_id), positives=(generation.generation,))
            key = (generation.operation_id, generation.stage_id)
            if generation.generation != 1 or generation.predecessor_generation is not None or key in generation_keys:
                raise PublicationInfrastructureError("invalid stage generation")
            generation_keys.add(key)
        if binding_keys != generation_keys or len(binding_keys) != len(bindings):
            raise PublicationInfrastructureError("orphan stage registration")
        if bindings and await self._access.one(scope,
                "SELECT operation_id FROM publication_operations WHERE operation_id=?", (operation_id,)) is None:
            raise PublicationInfrastructureError("stage registration has no operation")
        mismatched_operation = await self._access.one(scope, """SELECT 1 AS invalid
            FROM artifact_stage_bindings b JOIN publication_operations o ON o.operation_id=b.operation_id
            WHERE b.operation_id=? AND (b.world_uid != o.world_uid OR b.operation_kind != o.kind
              OR b.preparation_fingerprint != o.preparation_fingerprint) LIMIT 1""", (operation_id,))
        if mismatched_operation is not None:
            raise PublicationInfrastructureError("stage registration differs from immutable operation binding")
        for binding in bindings:
            try:
                _UID.validate_python(binding.stage_id, strict=True)
                OperationLeaseRef(operation_id=binding.operation_id, world_uid=binding.world_uid,
                    kind=OperationKind(binding.operation_kind), preparation_fingerprint=binding.preparation_fingerprint,
                    fence=binding.operation_fence)
                ArtifactRef(kind=ArtifactKind(binding.artifact_kind), format_key=RegistryKey[ArtifactFormatRegistry](binding.format_key),
                    format_version=binding.format_version, content_hash=binding.content_hash,
                    nbytes=binding.nbytes, row_count=binding.row_count)
            except (ValueError, TypeError) as error:
                raise PublicationInfrastructureError("invalid stage binding") from error
        acquisitions = await self._access.all_rows(scope, StageAcquisitionRow,
            "SELECT * FROM artifact_stage_acquisitions WHERE operation_id=?", (operation_id,))
        releases = await self._access.all_rows(scope, StageReleaseRow,
            "SELECT * FROM artifact_stage_releases WHERE operation_id=?", (operation_id,))
        completions = await self._access.all_rows(scope, StageCompletionRow,
            "SELECT * FROM artifact_stage_completions WHERE operation_id=?", (operation_id,))
        for completion in completions:
            _values(uids=(completion.operation_id, completion.stage_id, completion.claim_id, completion.artifact_id),
                    positives=(completion.generation,))
            if completion.generation != 1:
                raise PublicationInfrastructureError("invalid stage completion generation")
        acquired = set()
        released = set()
        for rows, destination in ((acquisitions, acquired), (releases, released)):
            for row in rows:
                _values(uids=(row.operation_id, row.stage_id, row.claim_id), positives=(row.generation,))
                key = (row.operation_id, row.stage_id, row.generation, row.claim_id)
                if row.generation != 1 or key in destination:
                    raise PublicationInfrastructureError("invalid stage execution identity")
                destination.add(key)
        if not released <= acquired:
            raise PublicationInfrastructureError("stage release has no exact acquisition")
        orphan = await self._access.one(scope, """SELECT 1 AS invalid FROM artifact_stage_acquisitions a
            LEFT JOIN artifact_stage_generations g ON g.operation_id=a.operation_id
              AND g.stage_id=a.stage_id AND g.generation=a.generation
            LEFT JOIN artifact_stage_bindings b ON b.operation_id=g.operation_id AND b.stage_id=g.stage_id
            WHERE a.operation_id=? AND (g.operation_id IS NULL OR b.operation_id IS NULL
              OR g.predecessor_generation IS NOT NULL) LIMIT 1""", (operation_id,))
        completion_orphan = await self._access.one(scope, """SELECT 1 AS invalid FROM artifact_stage_completions c
            LEFT JOIN artifact_stage_acquisitions a ON a.operation_id=c.operation_id
              AND a.stage_id=c.stage_id AND a.generation=c.generation AND a.claim_id=c.claim_id
            LEFT JOIN artifact_catalog k ON k.artifact_id=c.artifact_id
            LEFT JOIN artifact_stage_bindings b ON b.operation_id=c.operation_id AND b.stage_id=c.stage_id
            WHERE c.operation_id=? AND (a.operation_id IS NULL OR k.artifact_id IS NULL
              OR b.operation_id IS NULL OR k.kind != b.artifact_kind
              OR k.format_key != b.format_key OR k.format_version != b.format_version
              OR k.content_hash != b.content_hash OR k.nbytes != b.nbytes
              OR k.row_count IS NOT b.row_count) LIMIT 1""", (operation_id,))
        if orphan is not None or completion_orphan is not None:
            raise PublicationInfrastructureError("orphan stage execution facts")
        return acquired == released

    async def assert_drained(self, scope: CommitScope, operation_id: EntityUid) -> None:
        self._access.registry.check(scope, True)
        read = self._access.registry.read_only(scope)
        if not await self.is_drained(read, operation_id):
            raise OperationBusyError("operation still has full stage executions")
