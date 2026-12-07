"""Read and validate exact full metadata bases."""
from collections.abc import Mapping
from types import MappingProxyType
from pydantic import TypeAdapter
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.application.worldSnapshot.validation.missingPersistedSnapshotBase import MissingPersistedSnapshotBase
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.storage.historyStore import ISnapshotHistoryStore
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef


class SnapshotPinnedBaseReader:
    def __init__(self, history: ISnapshotHistoryStore) -> None:
        self._history = history

    async def load(
        self, validation: SnapshotValidationContext, *, scope: CommitReadScope,
        source_bases: Mapping[SnapshotRef, SnapshotEnvelope],
    ) -> Mapping[SnapshotRef, SnapshotEnvelope]:
        parents = ((None, validation.expected_world.snapshot_head),
                   *((i, head.expected_head) for i, head in enumerate(validation.expected_players)))
        bases: dict[SnapshotRef, SnapshotEnvelope] = {}
        missing = ValidatorAggregationHelper((MissingPersistedSnapshotBase,))
        visited: set[SnapshotRef] = set()
        adapter = TypeAdapter(SnapshotEnvelope)
        for player_index, ref in parents:
            if ref is None or ref in visited:
                continue
            visited.add(ref)
            scope.assert_active()
            try:
                metadata = source_bases[ref] if ref in source_bases else await self._history.read(ref, scope=scope)
                if metadata is None:
                    if ref in source_bases:
                        raise ValueError("cached base is not metadata")
                    missing.add(MissingPersistedSnapshotBase(snapshot=ref, player_index=player_index))
                    continue
                metadata = adapter.validate_python(metadata, strict=True)
                if metadata.ref != ref:
                    raise ValueError("pinned metadata identity mismatch")
                bases[ref] = metadata
            except PublicationInfrastructureError:
                raise
            except Exception as error:
                raise PublicationInfrastructureError("could not read exact pinned metadata") from error
        missing.raise_if_any(PublicationInfrastructureError)
        return MappingProxyType(bases)
