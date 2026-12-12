from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.db.repositories.sqlite.snapshotCore.operations.terminalCodec import StoredTerminalCodec
from app.db.repositories.sqlite.snapshotCore.operations.publicationEvidence import SqlitePublicationEvidence
from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts
from app.db.repositories.sqlite.artifacts.writerClaims import SqliteArtifactWriterClaims
"""Positive core identity and nominal registry-key contracts (4A1)."""

from app.dataModel.artifacts.references import (
    ArtifactFormatKey, ArtifactFormatMetadata, ArtifactFormatRegistry, ArtifactKind, ArtifactRef,
)
from app.dataModel.patch.registry.sectionMetadata import (
    PatchSectionMetadata, PatchSectionRegistry, SectionKey,
)
from app.dataModel.registryKey import RegistryKey
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation, WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, SnapshotRef, WorldSnapshotRef
from app.dataModel.worldSnapshot.sections.retention import SectionStateRetention, SectionHistoryRetention
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef
from tests.snapshotCore.support.fakeSection import HeaderOnlyPatch
from app.dataModel.patch.changes.header import PatchHeader
from app.dataModel.patch.sections.section import DomainSection, SectionHeader
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.preconditions.runtime import (
    RuntimeTargetVersion, TargetPresence, TargetVersionExpected,
)
from app.dataModel.patch.results.sectionResult import SectionRefused
from app.dataModel.validation.diagnostics.fieldPathError import FieldPathError


def section_state(key: SectionKey, snapshot: SnapshotRef) -> SectionStateRef:
    return SectionStateRef(snapshot=snapshot, section_key=key, format_version=1)


def history(key: SectionKey, snapshot: SnapshotRef) -> SectionHistoryRef:
    return SectionHistoryRef(snapshot=snapshot, section_key=key, format_version=1)


def artifact(key: ArtifactFormatKey, digest: RevisionHex) -> ArtifactRef:
    return ArtifactRef(kind=ArtifactKind.SQL_ROWS, format_key=key, format_version=1,
                       content_hash=digest, nbytes=100, row_count=2)


def world_publication(snapshot: WorldSnapshotRef, digest: RevisionHex) -> WorldPublicationRef:
    return WorldPublicationRef(world_uid=snapshot.world_uid, publication_id="publication",
                               pack_hash=digest, snapshot_head=snapshot,
                               active_timeline_id=snapshot.timeline_id, gameplay_started=True)


def player_head(snapshot: PlayerSnapshotRef) -> PlayerHeadExpectation:
    return PlayerHeadExpectation(player_uid=snapshot.player_uid, expected_head=snapshot)


def outcome(category: SnapshotApplyOutcomeKind) -> SnapshotApplyOutcomeKind:
    return category


section_key: SectionKey = RegistryKey[PatchSectionRegistry]("regions.state")
format_key: ArtifactFormatKey = RegistryKey[ArtifactFormatRegistry]("regions.state.rows")
section_registry = PatchSectionRegistry(entries=(
    PatchSectionMetadata(key=section_key, supported_versions=frozenset({1})),
))
format_registry = ArtifactFormatRegistry(entries=(
    ArtifactFormatMetadata(key=format_key, supported_versions=frozenset({1})),
))
category = outcome(SnapshotApplyOutcomeKind.CONFLICT)


def typed_section(header: SectionHeader, patch: PatchHeader) -> DomainSection[HeaderOnlyPatch]:
    return DomainSection[HeaderOnlyPatch](header=header, patches=(HeaderOnlyPatch(header=patch),))


from app.application.patch.contracts.assembly import IPatchSetAssembly
from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.dataModel.patch.results.assembly import PatchSetAssemblyResult
from tests.snapshotCore.support.fakeSection import FakeAssemblyInput, FakePatchSet


def typed_assembly(request: FakeAssemblyInput) -> PatchSetAssemblyResult[FakeSection]:
    service: IPatchSetAssembly[FakeAssemblyInput, FakePatchSet] = PatchSetAssembler(FakeAssemblyInput, FakePatchSet)
    return service.assemble(request)


def typed_request(publication: WorldPublicationRef, digest: RevisionHex,
                  section: DomainSection[HeaderOnlyPatch]) -> PatchSet[DomainSection[HeaderOnlyPatch]]:
    return PatchSet[DomainSection[HeaderOnlyPatch]](
        format_version=1, operation_id="op", preparation_fingerprint=digest,
        world_uid=publication.world_uid, timeline_id="main", turn_id=1,
        expected_world=publication, expected_players=(), sections=(section,),
    )


def expectation(version: RuntimeTargetVersion) -> TargetVersionExpected:
    return TargetVersionExpected(version=version, presence=TargetPresence.DELETED)


def refused(diagnostic: FieldPathError) -> SectionRefused:
    return SectionRefused(category=SnapshotApplyOutcomeKind.CONFLICT, diagnostics=(diagnostic,))

from app.dataModel.worldSnapshot.metadata.envelope import WorldSnapshotMetadata, PlayerSnapshotMetadata
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult, SnapshotCommitRefs
from app.dataModel.worldSnapshot.results.publication import PackActivationDisposition, GameplayStarted
from app.dataModel.worldSnapshot.events import SnapshotLogActivity, SnapshotLogRecord
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind, OperationPhase, OperationClaimKind
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.artifacts.lifecycle.operation.claim import OperationClaim, PublicationOwner
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.holders import ArtifactHolderRef, OperationHolder, SnapshotHolder
from app.dataModel.artifacts.lifecycle.gc import GcReport


def committed_result(refs: SnapshotCommitRefs, digest: RevisionHex) -> SnapshotApplyResult:
    return SnapshotApplyResult(category=SnapshotApplyOutcomeKind.COMMITTED, operation_id="op",
                               request_fingerprint=digest, committed=refs, diagnostics=())


def relation_diagnostics() -> SnapshotApplyRelationIssue:
    return SnapshotApplyRelationIssue(code=SnapshotApplyCode.GAMEPLAY_NOT_STARTED,
                                      section_key=None, player_uid=None, artifact=None)


def immutable_envelopes(world: WorldSnapshotRef, player: PlayerSnapshotRef,
                        state: SectionStateRef, history_ref: SectionHistoryRef,
                        digest: RevisionHex) -> tuple[WorldSnapshotMetadata, PlayerSnapshotMetadata]:
    return (
        WorldSnapshotMetadata(ref=world, parent=None, operation_id="op", turn_id=1,
            created_at="2026-10-30T00:00:00.000000Z", envelope_format_version=1, base_pack_hash=digest,
            states=(SectionStateRetention(state=state, artifacts=()),),
            history=(SectionHistoryRetention(history=history_ref, artifacts=()),)),
        PlayerSnapshotMetadata(ref=player, parent=None, operation_id="op", turn_id=1,
            created_at="2026-10-30T00:00:00.000000Z", envelope_format_version=1,
            states=(), history=()),
    )


def typed_lifecycle(lease: OperationLeaseRef, record: OperationRecord,
                    snapshot: SnapshotRef) -> tuple[OperationClaim, ArtifactHolderRef, GcReport]:
    claim: OperationClaim = PublicationOwner(lease=lease)
    holder: ArtifactHolderRef = SnapshotHolder(snapshot=snapshot)
    return claim, holder, GcReport(deleted=(), retained=record.leased_artifacts, failed=())


def lifecycle_event(digest: RevisionHex) -> SnapshotLogRecord:
    return SnapshotLogRecord(activity=SnapshotLogActivity.APPLY_COMMITTED, operation_id="op", world_uid="world",
        request_fingerprint=digest, timeline_id=None, snapshot_id=None, section_key=None,
        outcome=SnapshotApplyOutcomeKind.COMMITTED)

from app.application.patch.contracts.sectionHandler import DomainSectionHandler, SectionContract
from app.application.patch.registry.sectionRegistry import SectionRegistry
from tests.snapshotCore.support.fakeSection import FakeSectionRefused
from app.application.artifacts.contracts.formatBackend import ArtifactBackend, ArtifactFormatContract
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.worldSnapshot.contracts.commitScope import CommitScope, CommitReadScope, IDomainCommitBinding
from app.application.worldSnapshot.contracts.context import SnapshotValidationContext, SnapshotApplyContext
from app.application.worldSnapshot.storage.commitStore import IPublicationCommitStore
from app.application.worldSnapshot.storage.historyStore import ISnapshotHistoryStore
from tests.snapshotCore.support.fakeSection import FakeSection, FakeSectionHandler, FakeSectionCodec, FakePrepared


def register_typed_sections(contract: SectionContract[FakeSection], handler: FakeSectionHandler,
                            section: FakeSection) -> bytes:
    registry = SectionRegistry(FakeSectionRefused)
    registry.register(contract, handler, FakeSectionCodec(contract))
    return registry.resolve_codec(section).encode(section)


def register_typed_artifacts(contract: ArtifactFormatContract[FakePrepared],
                             backend: ArtifactBackend[FakePrepared], content: FakePrepared) -> bytes:
    registry = ArtifactFormatRegistryBinding()
    registry.register(contract, backend)
    exact_backend: ArtifactBackend[FakePrepared] = registry.resolve(contract)
    return registry.encode(exact_backend.contract, content)


async def pinned_publication_reads(store: IPublicationCommitStore, history: ISnapshotHistoryStore,
                                   ref: SnapshotRef) -> None:
    async with store.transaction("op") as scope:
        read_scope: CommitReadScope = scope.read_scope
        await history.read(ref, scope=read_scope)


def bound_domain_storage(binding: IDomainCommitBinding[FakeSectionHandler], scope: CommitScope) -> FakeSectionHandler:
    return binding.bind(scope)


from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.worldSnapshot.encoding.snapshotCodec import SnapshotEnvelopeCodec


def typed_patch_codec(codec: PatchSetCodec[FakeSection], request: PatchSet[FakeSection]) -> PatchSet[FakeSection]:
    return codec.decode(codec.encode(request))


def typed_snapshot_codec(world: WorldSnapshotMetadata, player: PlayerSnapshotMetadata) -> tuple[bytes, bytes]:
    codec = SnapshotEnvelopeCodec()
    return codec.encode(world), codec.encode(player)


from app.application.worldSnapshot.logging.snapshotLog import SnapshotLifecycleLog
from app.application.artifacts.logging.artifactLog import ArtifactLifecycleLog
from app.dataModel.artifacts.events import ArtifactLogRecord


def typed_lifecycle_emitters(snapshot: SnapshotLogRecord, artifact: ArtifactLogRecord) -> None:
    SnapshotLifecycleLog().emit(snapshot)
    ArtifactLifecycleLog().emit(artifact)


from app.db.models.snapshotCore.historyRows import WorldSnapshotRow
from app.db.models.snapshotCore.publicationRows import WorldPublicationRow


def sql_row_projection(snapshot: WorldSnapshotRow, publication: WorldPublicationRow) -> tuple[bytes, str, bool]:
    return snapshot.snapshot_data, snapshot.snapshot_checksum, publication.gameplay_started


from app.application.publication.contracts.operationStore import IOperationStore
from app.application.worldSnapshot.storage.publicationStore import (
    IWorldPublicationStore, IWorldPublicationInitializer, IPlayerPublicationStore,
)
from app.db.repositories.sqlite.snapshotCore.commitScope import SqlitePublicationCommitStore
from app.db.repositories.sqlite.snapshotCore.publications.worldPublicationStore import SqliteWorldPublicationStore
from app.db.repositories.sqlite.snapshotCore.publications.playerPublicationStore import SqlitePlayerPublicationStore
from app.db.repositories.sqlite.snapshotCore.history.snapshotHistoryStore import SqliteSnapshotHistoryStore
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore


def sqlite_ports(commits: SqlitePublicationCommitStore, world: SqliteWorldPublicationStore,
                 players: SqlitePlayerPublicationStore, history: SqliteSnapshotHistoryStore,
                 operations: SqliteOperationStore) -> tuple[IPublicationCommitStore, IWorldPublicationStore,
                     IWorldPublicationInitializer, IPlayerPublicationStore, ISnapshotHistoryStore, IOperationStore]:
    return commits, world, world, players, history, operations


async def explicit_world_claim(operations: IOperationStore, digest: RevisionHex) -> OperationClaim:
    return await operations.claim_publication(OperationKind.SNAPSHOT_APPLY, "op", "world", digest, digest)


from app.db.database import Database
from app.application.artifacts.staging.artifactStaging import ArtifactStagingService, TypedArtifactStager
from app.application.artifacts.staging.artifactReservationVerifier import ArtifactReservationVerifier
from app.application.artifacts.lifecycle.artifactGc import ArtifactGarbageCollector
from app.application.artifacts.contracts.stagingPort import IArtifactStaging
from pydantic import BaseModel
from app.application.artifacts.contracts.holderPort import IArtifactHolders
from app.application.artifacts.storage.artifactCatalog import IArtifactCatalog
from app.application.artifacts.logging.artifactLog import ArtifactLifecycleLog
from app.application.publication.service.operationLedger import OperationLedger
from pathlib import Path
from app.storage.artifacts.blobBackend import ContentAddressedBlobBackend
from app.application.artifacts.storage.artifactLeases import IArtifactLeases
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.shared.capabilities.scopeRegistry import SqliteScopeRegistry
from app.db.repositories.sqlite.shared.transactions.transactionDriver import SqliteTransactionDriver


from app.application.publication.contracts.resultBinding import PublicationResultBinding


def sqlite_composition(db: Database, binding: PublicationResultBinding) -> tuple[IPublicationCommitStore, IWorldPublicationStore,
        IWorldPublicationInitializer, IPlayerPublicationStore, ISnapshotHistoryStore, IOperationStore]:
    registry = SqliteScopeRegistry(db)
    driver = SqliteTransactionDriver()
    access = ScopedSqliteAccess(registry)
    commits = SqlitePublicationCommitStore(db, registry, driver)
    world = SqliteWorldPublicationStore(commits, access)
    players = SqlitePlayerPublicationStore(commits, access)
    history = SqliteSnapshotHistoryStore(commits, access)
    operations = SqliteOperationStore(commits, access, StoredTerminalCodec(binding=binding),
        SqlitePublicationEvidence(commits, world, players, access), SqliteOperationArtifacts(access),
        record_model=binding.record_model, writer_claims=SqliteArtifactWriterClaims(access), stage_drain=SqliteStageExecutionDrain(access))
    return sqlite_ports(commits, world, players, history, operations)


def blob_composition(db: Database, contract: ArtifactFormatContract[bytes],
                     leases: IArtifactLeases) -> ArtifactBackend[bytes]:
    return ContentAddressedBlobBackend(Path(db.path).resolve().parent / "artifacts", contract, leases)


def artifact_application[R: SnapshotApplyResult[BaseModel]](registry: ArtifactFormatRegistryBinding, catalog: IArtifactCatalog,
                         leases: IArtifactLeases[R], holders: IArtifactHolders, operations: IOperationStore[R],
                         log: ArtifactLifecycleLog, contract: ArtifactFormatContract[bytes]) -> IArtifactStaging[R]:
    ledger = OperationLedger(operations, leases)
    gc = ArtifactGarbageCollector(registry, catalog, holders, log)
    staging: IArtifactStaging[R] = ArtifactStagingService(registry, catalog, leases, holders, gc, ledger, log,
                                                    verifier=ArtifactReservationVerifier(registry, leases))
    typed: TypedArtifactStager[bytes, R] = TypedArtifactStager(contract, 1, registry, staging)
    return staging


from app.application.worldSnapshot.validation.receiptProvenance import validate_receipt_provenance
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.db.repositories.sqlite.snapshotCore.history.rowProjection import encode_history_row, decode_history_row
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope
from dataclasses import asdict


async def typed_operation_rows(access: ScopedSqliteAccess, scope: CommitReadScope) -> None:
    from typing import assert_type
    from app.db.models.snapshotCore.operationRows import PublicationOperationRow
    from app.db.models.artifacts.catalogRows import ArtifactCatalogRow

    row = await access.one_row(scope, PublicationOperationRow, "SELECT * FROM publication_operations")
    assert_type(row, PublicationOperationRow | None)
    if row is not None:
        assert_type(row.operation_id, str)
    rows = await access.all_rows(scope, ArtifactCatalogRow, "SELECT * FROM artifact_catalog")
    assert_type(rows, list[ArtifactCatalogRow])
    for artifact in rows:
        assert_type(artifact.nbytes, int)


def history_provenance_projection(metadata: SnapshotEnvelope, base: SnapshotEnvelope | None,
                                 receipts: tuple[SectionApplyReceipt, ...], world: WorldSnapshotMetadata,
                                 codec: SnapshotEnvelopeCodec) -> SnapshotEnvelope:
    validate_receipt_provenance(metadata, receipts, base, metadata.operation_id)
    row = encode_history_row(metadata, world, codec)
    return decode_history_row(asdict(row), metadata.ref, codec)


from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.dataModel.identity.uid import EntityUid
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.artifacts.holderStore import SqliteArtifactHolders


async def artifact_scope_capabilities(commits: SqlitePublicationCommitStore,
                                      access: ScopedSqliteAccess, ref: ArtifactRef,
                                      publication: CommitScope, operation_id: EntityUid) -> None:
    from typing import assert_type
    helper = SqliteArtifactScope(commits, access)
    assert_type(helper.commits, SqlitePublicationCommitStore)
    assert_type(helper.access, ScopedSqliteAccess)
    async with helper.guard(ref):
        async with helper.transaction(operation_id) as write:
            assert_type(write, CommitScope)
        async with helper.read_scope() as read:
            assert_type(read, CommitReadScope)
    async with helper.bind(publication):
        async with helper.transaction(operation_id) as borrowed:
            assert_type(borrowed, CommitScope)


def artifact_storage_ports(scopes: SqliteArtifactScope, operations: SqliteOperationStore,
                           artifacts: SqliteOperationArtifacts, history: SqliteSnapshotHistoryStore
                           ) -> tuple[IArtifactCatalog, IArtifactHolders, IArtifactLeases]:
    return SqliteArtifactCatalog(scopes, operations, artifacts, writer_claims=operations.writer_claims), SqliteArtifactHolders(scopes, operations, artifacts, history, stage_drain=SqliteStageExecutionDrain(scopes.access)), SqliteArtifactLeases(scopes, operations, artifacts, stage_drain=SqliteStageExecutionDrain(scopes.access))


from app.dataModel.artifacts.lifecycle.operation.record import OperationCancellationReason, OperationCancelled


def valid_cancellation_reason() -> OperationCancellationReason:
    return OperationCancelled(operation_id="op", reason=OperationCancellationReason.REQUESTED).reason


from app.dataModel.artifacts.lifecycle.gc import ArtifactGcFailure


def valid_gc_failure(failure: ArtifactGcFailure) -> GcReport:
    return GcReport(deleted=(), retained=(), failed=(failure,))


from app.dataModel.worldSnapshot.metadata.metadataRelationDetails import ForeignHistoryDetails, NoopStateDetails
from typing import assert_type
from app.dataModel.worldSnapshot.metadata.metadataIssues import SnapshotMetadataRelationIssue, SnapshotMetadataCode
from app.application.worldSnapshot.validation.receiptProvenance import StateProvenanceCode, state_provenance_codes
from app.application.worldSnapshot.validation.receiptFacts import AdmittedState


def metadata_diagnostic_types(history: SectionHistoryRef, state: SectionStateRef,
                              admitted: AdmittedState, world: WorldSnapshotRef) -> None:
    details = ForeignHistoryDetails(code=SnapshotMetadataCode.FOREIGN_HISTORY,
        section_index=0, history_index=1, history_ref=history)
    assert_type(details.history_ref, SectionHistoryRef)
    assert_type(NoopStateDetails(code=SnapshotMetadataCode.NOOP_STATE,
        section_index=0, state_index=1, state_ref=state).state_ref, SectionStateRef)
    assert_type(SnapshotMetadataRelationIssue(details=details, message="bad").code, SnapshotMetadataCode)
    assert_type(state_provenance_codes(admitted, assigned=world, base=None,
        changed_empty=False, replaces_same_owner_section=False), tuple[StateProvenanceCode, ...])


from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
from app.application.worldSnapshot.service.worldSnapshotService import WorldSnapshotService
from tests.snapshotCore.support.artifactApply import compose_artifacts
from tests.snapshotCore.support.fakeSection import FakeSection, FakeTargetIssue
from tests.snapshotCore.support.fixtures import SnapshotTestBundle
from tests.snapshotCore.support.publicApply import ArtifactFreePatchSet, HandlerStage, PublicTestSections, compose
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult


async def composed_attempts(bundle: SnapshotTestBundle, expected: WorldPublicationRef,
                            context: SnapshotValidationContext[FakeSection], key: SectionKey) -> None:
    service, request, handlers = await compose(bundle, expected)
    assert_type(service, WorldSnapshotService[PublicTestSections, FakeTargetIssue, SnapshotTestResult])
    assert_type(request, ArtifactFreePatchSet)
    assert_type(handlers[0].calls, list[HandlerStage])
    artifact_service, artifact_request, _, _, _ = await compose_artifacts(bundle, expected)
    assert_type(artifact_service, WorldSnapshotService[FakeSection, FakeTargetIssue, SnapshotTestResult])
    assert_type(artifact_request, FakePatchSet)
    assert_type(await artifact_service.apply(artifact_request), SnapshotTestResult)
    assert_type(context.admitted_sections.require(key, model=FakeSection), FakeSection)


from app.application.patch.registry.sectionRegistry import BoundSectionHandler
from tests.snapshotCore.support.publicApply import ArtifactFreeSection
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
from app.dataModel.patch.results.sectionResult import SectionValidation


async def mixed_dispatch(bound: BoundSectionHandler[FakeTargetIssue],
                         handler: DomainSectionHandler[ArtifactFreeSection, FakeTargetIssue],
                         section: ArtifactFreeSection, validation: SnapshotValidationContext[PublicTestSections],
                         apply: SnapshotApplyContext[PublicTestSections]) -> None:
    assert_type(await bound.validate(section, validation), SectionValidation[FakeTargetIssue])
    assert_type(await bound.apply(section, apply), SectionApplyReceipt | SectionRefused[FakeTargetIssue])
    assert_type(await handler.validate(section, validation), SectionValidation[FakeTargetIssue])
    assert_type(await handler.apply(section, apply), SectionApplyReceipt | SectionRefused[FakeTargetIssue])


from typing import Never
from app.application.patch.contracts.assembly import IPatchSetAssembly
from app.application.worldSnapshot.contracts.applyPort import IWorldSnapshotApply
from app.application.engine.contracts.nodeContract import NodeContract
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError, SnapshotOperationCancelledNodeError
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from app.dataModel.worldSnapshot.results.publication import PackActivationResult
from tests.lifecycle.support.timeLifecycleContracts import (
    TimeLifecycleAssemblyInput, TimeLifecyclePatchSet, TimeLifecycleSection, TimeLifecycleSnapshotApplyResult,
    TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, TimeLifecycleAssembleOutput, TimeLifecycleWriteOutput,
    TimeLifecyclePrepareState, TimeLifecycleWriteState,
)
from tests.lifecycle.support.nodes.writeChanges.timeLifecycleRegistration import PREPARE_CHANGES_CONTRACT, WRITE_CHANGES_CONTRACT
from tests.lifecycle.support.nodes.patchSet.timeLifecycleRegistration import ASSEMBLE_PATCH_SET_CONTRACT
from tests.lifecycle.support.nodes.snapshot.timeLifecycleRegistration import APPLY_SNAPSHOT_CONTRACT


async def mixed_time_lifecycle(assembly: IPatchSetAssembly[TimeLifecycleAssemblyInput, TimeLifecyclePatchSet],
        snapshot: IWorldSnapshotApply[TimeLifecycleSection, TimeLifecycleSnapshotApplyResult],
        request: TimeLifecycleAssemblyInput, patch_set: TimeLifecyclePatchSet,
        binding: PublicationResultBinding[TimeLifecycleSnapshotApplyResult],
        record: OperationRecord[TimeLifecycleSnapshotApplyResult],
        prepare_state: TimeLifecyclePrepareState, write_state: TimeLifecycleWriteState) -> None:
    assert_type(assembly.assemble(request), TimeLifecyclePatchSet | PatchSetAssemblyRefused)
    assert_type(await snapshot.apply(patch_set), TimeLifecycleSnapshotApplyResult)
    assert_type(binding.result_model, type[TimeLifecycleSnapshotApplyResult])
    assert_type(binding.record_model, type[OperationRecord[TimeLifecycleSnapshotApplyResult]])
    assert_type(record.terminal, TimeLifecycleSnapshotApplyResult | PackActivationResult | GameplayStarted | OperationCancelled | None)
    assert_type(prepare_state.request, TimeLifecycleChangesInput)
    assert_type(write_state.request, TimeLifecycleChangesInput)
    assert_type(PREPARE_CHANGES_CONTRACT, NodeContract[TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, Never])
    assert_type(ASSEMBLE_PATCH_SET_CONTRACT, NodeContract[TimeLifecycleAssemblyInput, TimeLifecycleAssembleOutput, Never])
    assert_type(APPLY_SNAPSHOT_CONTRACT, NodeContract[TimeLifecyclePatchSet, TimeLifecycleSnapshotApplyResult, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError])
    assert_type(WRITE_CHANGES_CONTRACT, NodeContract[TimeLifecycleChangesInput, TimeLifecycleWriteOutput, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError])
