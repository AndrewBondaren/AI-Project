"""Read and validate exact full metadata bases."""
from collections.abc import Mapping
from types import MappingProxyType
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.application.worldSnapshot.validation.missingPersistedSnapshotBase import MissingPersistedSnapshotBase
from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef


class SnapshotPinnedBaseReader:
    @staticmethod
    async def load(
        validation: SnapshotValidationContext, *, reader: SnapshotAttemptMetadataReader,
    ) -> Mapping[SnapshotRef, SnapshotEnvelope]:
        reader.assert_scope(validation.read_scope)
        parents = ((None, validation.expected_world.snapshot_head),
                   *((i, head.expected_head) for i, head in enumerate(validation.expected_players)))
        bases: dict[SnapshotRef, SnapshotEnvelope] = {}
        missing = ValidatorAggregationHelper((MissingPersistedSnapshotBase,))
        visited: set[SnapshotRef] = set()
        for player_index, ref in parents:
            if ref is None or ref in visited:
                continue
            visited.add(ref)
            try:
                metadata = await reader.read(ref)
                if metadata is None:
                    missing.add(MissingPersistedSnapshotBase(snapshot=ref, player_index=player_index))
                    continue
                bases[ref] = metadata
            except PublicationInfrastructureError:
                raise
            except Exception as error:
                raise PublicationInfrastructureError("could not read exact pinned metadata") from error
        missing.raise_if_any(PublicationInfrastructureError)
        return MappingProxyType(bases)
