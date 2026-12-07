"""Append ordered heads with the original conflict trace."""
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
from app.application.worldSnapshot.storage.publicationStore import IPlayerPublicationStore, IWorldPublicationStore
from app.dataModel.worldSnapshot.results.publication import (
    CasConflictTrace, CasDecision, CasStep, CasTransactionOutcome, PlayerCasMismatch, WorldCasMismatch,
)
from app.application.worldSnapshot.service.snapshotAttemptErrors import SnapshotCasConflict


class SnapshotPublicationCas:
    def __init__(self, world: IWorldPublicationStore, players: IPlayerPublicationStore) -> None:
        self._world, self._players = world, players

    async def publish(self, context: SnapshotApplyContext) -> None:
        validation, scope, target = context.validation, context.scope, context.next_publication
        expected = validation.expected_world
        assigned_players = {ref.player_uid: ref for ref in context.player_snapshots}
        operation_id = validation.operation_id
        world_result = await self._world.compare_append(scope, expected, target)
        if isinstance(world_result, WorldCasMismatch):
            step = CasStep(world_result.operation_id, target, CasDecision.MISMATCH)
            raise SnapshotCasConflict(CasConflictTrace(world_result, (step,), CasTransactionOutcome.PENDING))
        steps = [CasStep(operation_id, target, world_result)]
        for head in validation.expected_players:
            player_target = assigned_players[head.player_uid]
            result = await self._players.compare_append(scope, head, player_target, operation_id)
            if isinstance(result, PlayerCasMismatch):
                steps.append(CasStep(result.operation_id, player_target, CasDecision.MISMATCH))
                raise SnapshotCasConflict(CasConflictTrace(result, tuple(steps), CasTransactionOutcome.PENDING))
            steps.append(CasStep(operation_id, player_target, result))
