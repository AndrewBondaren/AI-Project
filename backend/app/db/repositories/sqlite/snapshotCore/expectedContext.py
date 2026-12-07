"""Expected-context admission for the existing SQLite publication transitions."""
from datetime import datetime, timezone
from types import MappingProxyType
from pydantic import BaseModel
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.service.snapshotAssignedTarget import SnapshotAssignedTarget
from app.application.worldSnapshot.service.snapshotAttemptErrors import _SnapshotValidationRefused
from app.application.worldSnapshot.storage.historyStore import ISnapshotHistoryStore
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, SnapshotRef, WorldSnapshotRef
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope, WorldSnapshotMetadata
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.db.repositories.sqlite.snapshotCore.publications.worldPublicationStore import SqliteWorldPublicationStore
from app.application.worldSnapshot.storage.publicationStore import IPlayerPublicationStore
from app.ids.deterministicIds import runtime_uid
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader


class SqliteSnapshotExpectedContext:
    def __init__(self, world: SqliteWorldPublicationStore, players: IPlayerPublicationStore,
                 history: ISnapshotHistoryStore) -> None:
        self._world, self._players, self._history = world, players, history

    async def assign[S: DomainSection](self, request: PatchSet[S], *,
                                      scope: CommitReadScope,
                                      metadata_reader: SnapshotAttemptMetadataReader | None = None) -> SnapshotAssignedTarget:
        scope.assert_active()
        reader = metadata_reader if metadata_reader is not None else SnapshotAttemptMetadataReader(self._history, scope)
        reader.assert_scope(scope)
        observed = await self._world.read(request.world_uid, scope=scope)
        errors = ValidatorAggregationHelper((SnapshotApplyRelationIssue,))
        if observed != request.expected_world:
            errors.add(SnapshotApplyRelationIssue(code=SnapshotApplyCode.WORLD_EXPECTATION_MISMATCH,
                section_key=None, player_uid=None, artifact=None))
        for expected in request.expected_players:
            actual = await self._players.read(expected.player_uid, scope=scope)
            if actual != expected.expected_head:
                errors.add(SnapshotApplyRelationIssue(code=SnapshotApplyCode.PLAYER_EXPECTATION_MISMATCH,
                    section_key=None, player_uid=expected.player_uid, artifact=None))
        if not observed.gameplay_started:
            errors.add(SnapshotApplyRelationIssue(code=SnapshotApplyCode.GAMEPLAY_NOT_STARTED,
                section_key=None, player_uid=None, artifact=None))
        if observed.active_timeline_id != request.timeline_id:
            errors.add(SnapshotApplyRelationIssue(code=SnapshotApplyCode.ACTIVE_TIMELINE_MISMATCH,
                section_key=None, player_uid=None, artifact=None))
        errors.raise_if_any(lambda issues: _SnapshotValidationRefused[BaseModel](
            SnapshotApplyOutcomeKind.CONFLICT, issues))

        # SQLite's publication reader has already admitted the supported transition.
        # Branch/attach remains deferred in that owner; this component adds no policy.
        bases: dict[SnapshotRef, SnapshotEnvelope] = {}
        next_turn = 1
        if observed.snapshot_head is not None:
            metadata = await reader.read(observed.snapshot_head)
            if not isinstance(metadata, WorldSnapshotMetadata):
                raise PublicationInfrastructureError("required world parent metadata is missing or has the wrong type")
            try:
                metadata = WorldSnapshotMetadata.model_validate(metadata, strict=True)
                if metadata.ref != observed.snapshot_head:
                    raise ValueError("world parent metadata identity mismatch")
            except (TypeError, ValueError) as error:
                raise PublicationInfrastructureError("invalid required world parent metadata") from error
            bases[metadata.ref] = metadata
            next_turn = metadata.turn_id + 1
        if request.turn_id != next_turn:
            raise _SnapshotValidationRefused[BaseModel](SnapshotApplyOutcomeKind.CONFLICT,
                (SnapshotApplyRelationIssue(code=SnapshotApplyCode.TURN_SEQUENCE_MISMATCH,
                    section_key=None, player_uid=None, artifact=None),))
        scope.assert_active()
        return SnapshotAssignedTarget(
            world_snapshot=WorldSnapshotRef(world_uid=request.world_uid,
                timeline_id=request.timeline_id, snapshot_id=runtime_uid()),
            player_snapshots=tuple(PlayerSnapshotRef(player_uid=head.player_uid, snapshot_id=runtime_uid())
                                  for head in request.expected_players),
            created_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
            bases=MappingProxyType(bases))
