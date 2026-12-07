"""Sequence Snapshot attempt steps within the publication owner transaction."""
from collections.abc import AsyncIterator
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


class WorldSnapshotService[S: DomainSection, D: BaseModel, T: SnapshotApplyResult[BaseModel]]:
    def __init__(self, registry: SectionRegistry[D], world: IWorldPublicationStore, players: IPlayerPublicationStore,
                 history: ISnapshotHistoryStore, *, publication_binding: PublicationResultBinding[T],
                 operations: IOperationStore[T], request_codec: PatchSetCodec[S]) -> None:
        validate_snapshot_composition(registry, request_codec, publication_binding, operations)
        self._history = history
        self._contexts = SnapshotAttemptContextBuilder(registry=registry)
        dependencies = SnapshotPreparedDependencyValidator(fingerprints=SectionFingerprint(registry))
        self._request_validator = SnapshotRequestValidator(request_codec)
        self._admission = SnapshotPublicationAdmission(publication_binding, operations)
        self._validation = SnapshotSectionValidation(registry, self._contexts, dependencies)
        self._bases = SnapshotPinnedBaseReader(history)
        self._sections = SnapshotSectionApplication(registry, self._contexts, SnapshotReceiptValidator())
        self._cas = SnapshotPublicationCas(world, players)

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
                               ) -> AsyncIterator[tuple[SnapshotApplyContext, tuple[SectionApplyReceipt, ...]]]:
        """Apply validated sections, allow metadata and handoff, then CAS before outer commit."""
        context = self._contexts.build_apply(scope, validation, sections, snapshot, players,
            bases=bases, request=request)
        receipts: list[SectionApplyReceipt] = []
        for section_index, section in enumerate(sections):
            receipts.append(await self._sections.apply(section, section_index, context, bases, request))
        yield context, tuple(receipts)
        await self._cas.publish(context)
