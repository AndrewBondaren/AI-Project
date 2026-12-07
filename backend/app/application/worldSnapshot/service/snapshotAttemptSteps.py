"""Sequence Snapshot attempt steps within the publication owner transaction."""
from collections.abc import AsyncGenerator
from collections.abc import Mapping
from contextlib import asynccontextmanager
from pydantic import BaseModel
from app.application.publication.contracts.resultBinding import PublicationResultBinding
from app.application.artifacts.contracts.holderPort import IArtifactHolders
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.worldSnapshot.contracts.commitScope import CommitScope
from app.application.worldSnapshot.validation.snapshotReceiptValidator import SnapshotReceiptValidator
from app.application.worldSnapshot.service.attemptContextBuilder import SnapshotAttemptContextBuilder
from app.application.worldSnapshot.validation.preparedDependencyValidator import SnapshotPreparedDependencyValidator
from app.application.patch.encoding.sectionFingerprint import SectionFingerprint
from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.worldSnapshot.validation.snapshotRequestValidator import SnapshotRequestValidator
from app.dataModel.patch.request.patchSet import PatchSet
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext, SnapshotValidationContext
from app.application.publication.contracts.operationStore import IOperationStore
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationOwner
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.application.worldSnapshot.service.snapshotMetadataBuilder import SnapshotMetadataBuilder
from app.application.worldSnapshot.storage.historyStore import ISnapshotHistoryStore
from app.dataModel.worldSnapshot.metadata.envelope import CreatedAtUtc, SnapshotEnvelope
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.application.worldSnapshot.storage.publicationStore import IPlayerPublicationStore, IWorldPublicationStore
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, SnapshotRef, WorldSnapshotRef
from app.application.worldSnapshot.service.snapshotComposition import validate_snapshot_composition
from app.application.worldSnapshot.service.snapshotPublicationAdmission import SnapshotPublicationAdmission
from app.application.worldSnapshot.validation.snapshotSectionValidation import SnapshotSectionValidation
from app.application.worldSnapshot.service.snapshotPinnedBaseReader import SnapshotPinnedBaseReader
from app.application.worldSnapshot.service.snapshotSectionApplication import SnapshotSectionApplication
from app.application.worldSnapshot.service.snapshotPublicationCas import SnapshotPublicationCas
from app.application.worldSnapshot.validation.retentionClosure import operation_handoff_refs
from app.dataModel.patch.registry.sectionMetadata import SectionKey
from app.application.worldSnapshot.storage.publicationStore import IExactWorldPublicationReader
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from app.application.worldSnapshot.service.sectionSourceResolver import SnapshotSectionSourceResolver
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceRequest, SectionSourceBinding


class SnapshotAttemptSteps[S: DomainSection, D: BaseModel, T: SnapshotApplyResult[BaseModel]]:
    def __init__(self, registry: SectionRegistry[D], world: IWorldPublicationStore, players: IPlayerPublicationStore,
                 history: ISnapshotHistoryStore, *, publication_binding: PublicationResultBinding[T],
                 operations: IOperationStore[T], request_codec: PatchSetCodec[S],
                 source_required_keys: tuple[SectionKey, ...] = (),
                 exact_publications: IExactWorldPublicationReader | None = None) -> None:
        validate_snapshot_composition(registry, request_codec, publication_binding, operations)
        if source_required_keys and exact_publications is None:
            raise ValueError("required sources need an exact publication reader")
        self._source_required_keys, self._exact_publications = source_required_keys, exact_publications
        self._history = history
        self._operations, self._publication_binding = operations, publication_binding
        self._contexts = SnapshotAttemptContextBuilder(registry=registry, source_required_keys=source_required_keys)
        dependencies = SnapshotPreparedDependencyValidator(fingerprints=SectionFingerprint(registry))
        self._request_validator = SnapshotRequestValidator(request_codec)
        self._admission = SnapshotPublicationAdmission(publication_binding, operations)
        self._validation = SnapshotSectionValidation(registry, self._contexts, dependencies)
        self._bases = SnapshotPinnedBaseReader(history)
        self._sections = SnapshotSectionApplication(registry, self._contexts, SnapshotReceiptValidator())
        self._cas = SnapshotPublicationCas(world, players)

    async def _resolve_section_sources(self, request: PatchSet[S], *, scope: CommitReadScope,
                                       metadata: SnapshotAttemptMetadataReader) -> tuple[SectionSourceBinding, ...]:
        metadata.assert_scope(scope)
        required = tuple(section.header.key for section in request.sections
                         if section.header.key in self._source_required_keys)
        if not required:
            return ()
        if self._exact_publications is None:
            raise ValueError("missing exact publication reader")
        resolver = SnapshotSectionSourceResolver(self._exact_publications, metadata)
        sources: list[SectionSourceBinding] = []
        for key in required:
            sources.append(await resolver.resolve(SectionSourceRequest(
                publication=request.expected_world, section_key=key), scope=scope))
        return tuple(sources)

    async def _admit_and_claim(self, request: PatchSet[S]) -> PublicationOwner | T:
        checked, fingerprint = self._request_validator.admit(request)
        return await self._admission.claim(checked.operation_id, checked.world_uid,
            checked.preparation_fingerprint, fingerprint)

    async def _append_metadata_and_handoff(
        self, context: SnapshotApplyContext, turn_id: int, created_at: CreatedAtUtc,
        receipts: tuple[SectionApplyReceipt, ...],
        *, bases: Mapping[SnapshotRef, SnapshotEnvelope],
        holders: IArtifactHolders, lease: OperationLeaseRef,
    ) -> None:
        """Publish derived closures and transfer selected holds in the caller's writer scope."""
        envelopes = await self._append_metadata(context, turn_id, created_at, receipts, bases=bases)
        held = await holders.read_operation_held(context.scope, lease)
        transferred = operation_handoff_refs(envelopes, held)
        await holders.handoff(context.scope, lease, tuple(envelope.ref for envelope in envelopes), transferred)

    async def _append_metadata(self, context: SnapshotApplyContext, turn_id: int, created_at: CreatedAtUtc,
                               receipts: tuple[SectionApplyReceipt, ...], *,
                               bases: Mapping[SnapshotRef, SnapshotEnvelope]) -> tuple[SnapshotEnvelope, ...]:
        envelopes = SnapshotMetadataBuilder.build(context, turn_id, created_at, receipts, bases)
        for envelope in envelopes:
            await self._history.append(context.scope, envelope, receipts)
        return envelopes

    @asynccontextmanager
    async def _apply_to_target(self, scope: CommitScope, validation: SnapshotValidationContext,
                               sections: tuple[DomainSection, ...], snapshot: WorldSnapshotRef,
                               players: tuple[PlayerSnapshotRef, ...], *,
                               bases: Mapping[SnapshotRef, SnapshotEnvelope], request: PatchSet[S],
                               ) -> AsyncGenerator[tuple[SnapshotApplyContext, tuple[SectionApplyReceipt, ...]], None]:
        """Apply validated sections, allow metadata and handoff, then CAS before outer commit."""
        context = self._contexts.build_apply(scope, validation, sections, snapshot, players,
            bases=bases, request=request)
        receipts: list[SectionApplyReceipt] = []
        for section_index, section in enumerate(sections):
            receipts.append(await self._sections.apply(section, section_index, context, bases, request))
        yield context, tuple(receipts)
        await self._cas.publish(context)
