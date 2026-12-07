"""Bind validation and apply contexts to the same admitted attempt producer."""
from collections.abc import Mapping
from pydantic import BaseModel, TypeAdapter
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.worldSnapshot.contracts.commitScope import CommitScope, CommitReadScope
from app.application.worldSnapshot.validation.receiptProvenance import collect_pinned_base_issues
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.sections.dependency import SectionDependency
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext, SnapshotValidationContext
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, SnapshotRef, WorldSnapshotRef
from app.ids.deterministicIds import runtime_uid
from app.application.worldSnapshot.contracts.admittedSectionView import AdmittedSectionView
from app.dataModel.patch.registry.sectionMetadata import SectionKey
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceBinding, SnapshotSectionSource


def _immutable(value: object) -> bool:
    if isinstance(value, BaseModel):
        return bool(type(value).model_config.get("frozen")) and all(
            _immutable(getattr(value, name)) for name in type(value).model_fields)
    if isinstance(value, (tuple, frozenset)):
        return all(_immutable(item) for item in value)
    return value is None or isinstance(value, (str, bytes, int, float, bool))


class SnapshotAttemptContextBuilder[D: BaseModel]:
    def __init__(self, *, registry: SectionRegistry[D], source_required_keys: tuple[SectionKey, ...] = ()) -> None:
        self._registry = registry
        self._producer = object()
        TypeAdapter(tuple[SectionKey, ...]).validate_python(source_required_keys, strict=True)
        if len(set(source_required_keys)) != len(source_required_keys):
            raise ValueError("duplicate required source key")
        for key in source_required_keys:
            registry.require(key)
        self._source_required_keys = source_required_keys

    def _check_sources[S: DomainSection](self, request: PatchSet[S], sources: tuple[SectionSourceBinding, ...]) -> None:
        TypeAdapter(tuple[SectionSourceBinding, ...]).validate_python(sources, strict=True)
        required = tuple(section.header.key for section in request.sections
                         if section.header.key in self._source_required_keys)
        actual = tuple(source.state_ref.section_key if isinstance(source, SnapshotSectionSource)
                       else source.section_key for source in sources)
        if actual != required or any(source.query_publication != request.expected_world for source in sources):
            raise PublicationInfrastructureError("source bindings do not cover the exact admitted request")

    def build[S: DomainSection](self, request: PatchSet[S], *, scope: CommitReadScope,
                                resolved_dependencies: tuple[SectionDependency, ...],
                                section_sources: tuple[SectionSourceBinding, ...] = ()) -> SnapshotValidationContext:
        scope.assert_active()
        type(request).model_validate(request, strict=True)
        if not _immutable(request):
            raise PublicationInfrastructureError("admitted request must be deeply immutable")
        TypeAdapter(tuple[SectionDependency, ...]).validate_python(resolved_dependencies, strict=True)
        if not _immutable(resolved_dependencies):
            raise PublicationInfrastructureError("resolved dependencies must be immutable")
        for section in request.sections:
            self._registry.resolve(section)
        self._check_sources(request, section_sources)
        view = AdmittedSectionView(request, scope, request.sections, self._producer)
        context = SnapshotValidationContext(request.operation_id, request.expected_world,
            request.expected_players, resolved_dependencies, scope, view, section_sources)
        view._bind_context(context, producer=self._producer)
        return context

    def assert_bound[S: DomainSection](self, context: SnapshotValidationContext, *,
                                       request: PatchSet[S], scope: CommitReadScope) -> None:
        context.admitted_sections.assert_bound(request, scope)
        context.admitted_sections._assert_context(context, producer=self._producer)
        self._check_sources(request, context.section_sources)
        if (context.read_scope is not scope or context.operation_id != request.operation_id
                or context.expected_world != request.expected_world or context.expected_players != request.expected_players):
            raise PublicationInfrastructureError("validation context differs from admitted attempt")
        for section in request.sections:
            self._registry.resolve(section)

    def build_apply[S: DomainSection](
        self, scope: CommitScope, validation: SnapshotValidationContext,
        sections: tuple[DomainSection, ...], snapshot: WorldSnapshotRef,
        players: tuple[PlayerSnapshotRef, ...], *, bases: Mapping[SnapshotRef, SnapshotEnvelope],
        request: PatchSet[S],
    ) -> SnapshotApplyContext:
        expected = validation.expected_world
        if sections is not request.sections:
            raise PublicationInfrastructureError("apply sections differ from admitted request")
        self.assert_bound(validation, request=request, scope=scope.read_scope)
        base_issues = collect_pinned_base_issues(validation, bases)
        if base_issues:
            raise PublicationInfrastructureError(base_issues)
        assigned_players = {ref.player_uid: ref for ref in players}
        expected_uids = {head.player_uid for head in validation.expected_players}
        if (len(assigned_players) != len(players) or len(expected_uids) != len(validation.expected_players)
                or assigned_players.keys() != expected_uids):
            raise ValueError("assigned player snapshots must match the expected participants")
        target = WorldPublicationRef(world_uid=expected.world_uid, publication_id=runtime_uid(),
            snapshot_head=snapshot, pack_hash=expected.pack_hash, gameplay_started=expected.gameplay_started,
            active_timeline_id=expected.active_timeline_id)
        return SnapshotApplyContext(validation=validation, world_snapshot=snapshot,
            player_snapshots=players, scope=scope, next_publication=target)
