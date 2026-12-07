"""Resolve declared dependencies against exact retained state in pinned bases."""
from pydantic import BaseModel
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from app.application.worldSnapshot.service.snapshotAttemptErrors import _SnapshotValidationRefused
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.patch.sections.dependency import PublishedSectionDependency, SectionDependency
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class SnapshotPublishedDependencyResolver:
    def __init__(self, metadata: SnapshotAttemptMetadataReader) -> None:
        self._metadata = metadata

    async def resolve[S: DomainSection](self, request: PatchSet[S]) -> tuple[SectionDependency, ...]:
        errors = ValidatorAggregationHelper((SnapshotApplyRelationIssue,))
        resolved: list[SectionDependency] = []
        players = {head.player_uid: head.expected_head for head in request.expected_players}
        for section in request.sections:
            mismatch = False
            for dependency in section.header.depends_on:
                if isinstance(dependency, PublishedSectionDependency):
                    owner = dependency.section_ref.snapshot
                    if isinstance(owner, WorldSnapshotRef):
                        base = request.expected_world.snapshot_head if owner.world_uid == request.world_uid else None
                    else:
                        base = players.get(owner.player_uid)
                    if base is None:
                        mismatch = True
                        continue
                    metadata = await self._metadata.read(base)
                    if metadata is None:
                        raise PublicationInfrastructureError("required published dependency base is missing")
                    if not any(entry.state == dependency.section_ref for entry in metadata.states):
                        mismatch = True
                        continue
                if dependency not in resolved:
                    resolved.append(dependency)
            if mismatch:
                errors.add(SnapshotApplyRelationIssue(code=SnapshotApplyCode.DEPENDENCY_MISMATCH,
                    section_key=section.header.key, player_uid=None, artifact=None))
        errors.raise_if_any(lambda issues: _SnapshotValidationRefused[BaseModel](
            SnapshotApplyOutcomeKind.REJECTED, issues))
        return tuple(resolved)
