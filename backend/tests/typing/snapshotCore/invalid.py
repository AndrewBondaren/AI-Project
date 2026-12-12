"""Each marked line must be rejected without unrelated diagnostics."""
# pyright: reportIncompatibleMethodOverride=error

from pydantic import BaseModel
from app.application.publication.contracts.resultBinding import PublicationResultBinding
from tests.lifecycle.support.snapshotContracts import MockSnapshotApplyResult
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult


def incompatible_current_binding(value: PublicationResultBinding[SnapshotTestResult]) -> PublicationResultBinding[MockSnapshotApplyResult]:
    return value  # EXPECT: reportReturnType


def foreign_current_result(value: PublicationResultBinding[BaseModel]) -> None:  # EXPECT: reportInvalidTypeArguments
    pass


from app.application.worldSnapshot.contracts.applyPort import IWorldSnapshotApply
from tests.lifecycle.support.snapshotContracts import MockSectionUnion, MockSubjectIssue
from tests.snapshotCore.support.fakeSection import FakeTargetIssue, FakeSection, FakePatchSet


def foreign_current_diagnostics(fake: FakeTargetIssue, mock: MockSubjectIssue) -> None:
    MockSnapshotApplyResult(category=SnapshotApplyOutcomeKind.REJECTED, operation_id="op", request_fingerprint="a" * 64, committed=None, diagnostics=(fake,))  # EXPECT: reportArgumentType
    SnapshotTestResult(category=SnapshotApplyOutcomeKind.REJECTED, operation_id="op", request_fingerprint="a" * 64, committed=None, diagnostics=(mock,))  # EXPECT: reportArgumentType


async def wrong_snapshot_input(port: IWorldSnapshotApply[MockSectionUnion, MockSnapshotApplyResult], request: FakePatchSet) -> None:
    await port.apply(request)  # EXPECT: reportArgumentType

from app.dataModel.artifacts.references import ArtifactFormatKey
from app.dataModel.patch.registry.sectionMetadata import SectionKey
from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation, WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, WorldSnapshotRef
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef
from app.dataModel.artifacts.references import ArtifactRef
from tests.snapshotCore.support.fakeSection import HeaderOnlyPatch
from app.dataModel.patch.changes.header import PatchHeader
from app.dataModel.patch.sections.section import DomainSection, SectionHeader
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.preconditions.runtime import TargetVersionExpected, TargetPresence
from app.dataModel.patch.results.sectionResult import SectionRefused
from app.dataModel.validation.diagnostics.fieldPathError import FieldPathError


def needs_section(key: SectionKey) -> None:
    pass


def needs_format(key: ArtifactFormatKey) -> None:
    pass


def needs_world(ref: WorldSnapshotRef) -> None:
    pass


def needs_history(ref: SectionHistoryRef) -> None:
    pass


def needs_state(ref: SectionStateRef) -> None:
    pass


def needs_outcome(value: SnapshotApplyOutcomeKind) -> None:
    pass


def different_keys(section: SectionKey, artifact: ArtifactFormatKey) -> None:
    needs_section(artifact)  # EXPECT: reportArgumentType
    needs_format(section)  # EXPECT: reportArgumentType


def different_refs(world: WorldSnapshotRef, player: PlayerSnapshotRef,
                   state: SectionStateRef, history: SectionHistoryRef) -> None:
    needs_world(player)  # EXPECT: reportArgumentType
    needs_history(state)  # EXPECT: reportArgumentType
    needs_state(history)  # EXPECT: reportArgumentType
    PlayerHeadExpectation(player_uid="player", expected_head=world)  # EXPECT: reportArgumentType
    WorldPublicationRef(world_uid="world", publication_id="p", pack_hash=None,
                        snapshot_head=player, active_timeline_id=None, gameplay_started=False)  # EXPECT: reportArgumentType


needs_outcome("committed")  # EXPECT: reportArgumentType


def needs_patch_request(request: PatchSet[DomainSection[HeaderOnlyPatch]]) -> None:
    pass


def different_payloads(header: SectionHeader, artifact: ArtifactRef,
                       wrong_request: PatchSet[FakeSection],
                       diagnostic: FieldPathError) -> None:
    DomainSection[HeaderOnlyPatch](header=header, patches=(artifact,))  # EXPECT: reportArgumentType
    needs_patch_request(wrong_request)  # EXPECT: reportArgumentType
    TargetVersionExpected(version=artifact, presence=TargetPresence.PRESENT)  # EXPECT: reportArgumentType
    SectionRefused(category="conflict", diagnostics=(diagnostic,))  # EXPECT: reportArgumentType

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


def needs_runtime_kind(kind: OperationKind) -> None:
    pass


def needs_phase(phase: OperationPhase) -> None:
    pass


def needs_holder(holder: ArtifactHolderRef) -> None:
    pass


def different_lifecycle_types(world: WorldSnapshotRef, player: PlayerSnapshotRef,
                              lease: OperationLeaseRef, state: SectionStateRef,
                              commit: SnapshotCommitRefs, publication: WorldPublicationRef) -> None:
    SnapshotCommitRefs(world_snapshot=player, player_snapshots=(), publication=publication)  # EXPECT: reportArgumentType
    SnapshotCommitRefs(world_snapshot=world, player_snapshots=(world,), publication=publication)  # EXPECT: reportArgumentType
    needs_runtime_kind(OperationPhase.READY)  # EXPECT: reportArgumentType
    needs_phase(SnapshotApplyOutcomeKind.COMMITTED)  # EXPECT: reportArgumentType
    needs_runtime_kind(OperationClaimKind.OWNER)  # EXPECT: reportArgumentType
    needs_outcome(PackActivationDisposition.ACTIVE)  # EXPECT: reportArgumentType
    needs_holder(lease)  # EXPECT: reportArgumentType
    OperationHolder(lease=world)  # EXPECT: reportArgumentType
    SnapshotHolder(snapshot=publication)  # EXPECT: reportArgumentType
    SnapshotApplyResult(category="committed", operation_id="op", request_fingerprint="a" * 64, committed=commit, diagnostics=())  # EXPECT: reportArgumentType
    SnapshotLogRecord(activity=SnapshotLogActivity.APPLY_STARTED, operation_id="op", world_uid="world", request_fingerprint=None, timeline_id=None, snapshot_id=None, section_key=None, outcome=OperationPhase.TERMINAL)  # EXPECT: reportArgumentType
    WorldSnapshotMetadata(ref=player, parent=None, operation_id="op", turn_id=1, created_at="2026-10-30T00:00:00.000000Z", envelope_format_version=1, base_pack_hash="a" * 64, states=(), history=())  # EXPECT: reportArgumentType
    PlayerSnapshotMetadata(ref=player, parent=world, operation_id="op", turn_id=1, created_at="2026-10-30T00:00:00.000000Z", envelope_format_version=1, states=(), history=())  # EXPECT: reportArgumentType
    WorldSnapshotMetadata(ref=world, parent=None, operation_id="op", turn_id=1, created_at="2026-10-30T00:00:00.000000Z", envelope_format_version=1, base_pack_hash="a" * 64, states=(), history=(state,))  # EXPECT: reportArgumentType
    from app.dataModel.worldSnapshot.sections.retention import SectionStateRetention, SectionHistoryRetention
    from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
    SectionHistoryRetention(history=state, artifacts=())  # EXPECT: reportArgumentType
    SectionStateRetention(state=world, artifacts=())  # EXPECT: reportArgumentType
    SnapshotApplyRelationIssue(code="gameplay_not_started", section_key=None, player_uid=None, artifact=None)  # EXPECT: reportArgumentType
    SnapshotApplyRelationIssue(code=SnapshotApplyCode.GAMEPLAY_NOT_STARTED, section_key=None, player_uid=None, artifact=world)  # EXPECT: reportArgumentType

from app.application.patch.contracts.sectionCodec import SectionCodec
from app.application.patch.contracts.sectionHandler import DomainSectionHandler, SectionContract
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.artifacts.contracts.formatBackend import ArtifactBackend, ArtifactFormatContract
from app.application.artifacts.staging.artifactStaging import TypedArtifactStager
from app.application.artifacts.staging.artifactStaging import ArtifactStagingService
from app.application.artifacts.contracts.stagingPort import IArtifactStaging
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier


async def wrong_publication_verification(port: IArtifactStaging[SnapshotTestResult],
                                        verifier: SnapshotArtifactVerifier[SnapshotTestResult],
                                        ref: ArtifactRef, lease: OperationLeaseRef) -> None:
    await port.verify_for_publication(lease, lease)  # EXPECT: reportArgumentType
    await verifier.verify(ref, ref)  # EXPECT: reportArgumentType


def wrong_staging_result(service: ArtifactStagingService[SnapshotTestResult]) -> IArtifactStaging[MockSnapshotApplyResult]:
    return service  # EXPECT: reportReturnType


def mixed_staging_constructors(mock: ArtifactStagingService[MockSnapshotApplyResult],
                               snapshot: ArtifactStagingService[SnapshotTestResult]) -> None:
    ArtifactStagingService(mock._registry, mock._catalog, mock._leases,
        mock._holders, mock._gc, snapshot._ledger, mock._log, verifier=mock._verifier)  # EXPECT: reportArgumentType
    ArtifactStagingService(snapshot._registry, snapshot._catalog, snapshot._leases,
        snapshot._holders, snapshot._gc, mock._ledger, snapshot._log, verifier=snapshot._verifier)  # EXPECT: reportArgumentType

from collections.abc import Callable
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.worldSnapshot.contracts.commitScope import CommitScope, CommitReadScope, IDomainCommitBinding
from app.application.worldSnapshot.contracts.context import SnapshotValidationContext, SnapshotApplyContext
from app.application.worldSnapshot.storage.commitStore import IPublicationCommitStore
from app.application.worldSnapshot.storage.historyStore import ISnapshotHistoryStore
from tests.snapshotCore.support.fakeSection import FakeSection, FakeSectionHandler, FakePrepared


async def invalid_typed_stage(stager: TypedArtifactStager[bytes, SnapshotTestResult], lease: OperationLeaseRef,
                              content: FakePrepared) -> None:
    await stager.stage(lease, content)  # EXPECT: reportArgumentType


def invalid_row_projection(contract: ArtifactFormatContract[FakePrepared]) -> None:
    bad: Callable[[FakePrepared], str] = lambda value: "two"
    contract_with_wrong_count = ArtifactFormatContract(key=contract.key, kind=contract.kind,
        supported_versions=contract.supported_versions, content_model=FakePrepared,
        encode=contract.encode, decode=contract.decode, row_count=bad)  # EXPECT: reportArgumentType


def write_capability(scope: CommitScope) -> None:
    pass


from tests.snapshotCore.support.fakeSection import FakeSectionRefused, FakeTargetIssue


def wrong_handler_binding(contract: SectionContract[FakeSection],
                          handler: DomainSectionHandler[DomainSection[HeaderOnlyPatch], FakeTargetIssue],
                          codec: SectionCodec[FakeSection]) -> None:
    SectionRegistry(FakeSectionRefused).register(contract, handler, codec)  # EXPECT: reportArgumentType


def wrong_codec_binding(contract: SectionContract[FakeSection], handler: FakeSectionHandler,
                        codec: SectionCodec[DomainSection[HeaderOnlyPatch]]) -> None:
    SectionRegistry(FakeSectionRefused).register(contract, handler, codec)  # EXPECT: reportArgumentType


def wrong_artifact_binding(contract: ArtifactFormatContract[bytes],
                           rows: ArtifactBackend[FakePrepared], content: FakePrepared) -> None:
    registry = ArtifactFormatRegistryBinding()
    registry.register(contract, rows)  # EXPECT: reportArgumentType
    registry.encode(contract, content)  # EXPECT: reportArgumentType


def wrong_scope_capabilities(read: CommitReadScope, binding: IDomainCommitBinding[FakeSectionHandler]) -> None:
    write_capability(read)  # EXPECT: reportArgumentType
    binding.bind(read)  # EXPECT: reportArgumentType


def wrong_context_capabilities(validation: SnapshotValidationContext, player: PlayerSnapshotRef,
                               world: WorldSnapshotRef, scope: CommitScope, read: CommitReadScope) -> None:
    SnapshotApplyContext(validation=validation, next_publication=validation.expected_world, world_snapshot=player, player_snapshots=(), scope=scope)  # EXPECT: reportArgumentType
    SnapshotApplyContext(validation=validation, next_publication=validation.expected_world, world_snapshot=world, player_snapshots=(), scope=read)  # EXPECT: reportArgumentType
    SnapshotApplyContext(validation=validation, next_publication=world, world_snapshot=world, player_snapshots=(), scope=scope)  # EXPECT: reportArgumentType


async def wrong_history_scope(history: ISnapshotHistoryStore, read: CommitReadScope,
                              metadata: WorldSnapshotMetadata) -> None:
    await history.append(read, metadata, ())  # EXPECT: reportArgumentType


from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.worldSnapshot.encoding.snapshotCodec import SnapshotEnvelopeCodec


def wrong_codec_input(codec: PatchSetCodec[FakeSection], wrong_request: PatchSet[DomainSection[HeaderOnlyPatch]],
                      publication: WorldPublicationRef) -> None:
    codec.encode(wrong_request)  # EXPECT: reportArgumentType
    SnapshotEnvelopeCodec().encode(publication)  # EXPECT: reportArgumentType


from app.application.worldSnapshot.logging.snapshotLog import SnapshotLifecycleLog
from app.application.artifacts.logging.artifactLog import ArtifactLifecycleLog
from app.dataModel.artifacts.events import ArtifactLogRecord


def wrong_event_models(snapshot: SnapshotLogRecord, artifact: ArtifactLogRecord) -> None:
    SnapshotLifecycleLog().emit(artifact)  # EXPECT: reportArgumentType
    ArtifactLifecycleLog().emit(snapshot)  # EXPECT: reportArgumentType
    SnapshotLifecycleLog().emit({"activity": "apply_started"})  # EXPECT: reportArgumentType


from app.db.models.snapshotCore.historyRows import WorldSnapshotRow


def cannot_mutate_historical_sql_row(row: WorldSnapshotRow) -> None:
    row.turn_id = 2  # EXPECT: reportAttributeAccessIssue


from app.db.repositories.sqlite.snapshotCore.publications.worldPublicationStore import SqliteWorldPublicationStore
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore


async def invalid_sqlite_capability(world: SqliteWorldPublicationStore, read: CommitReadScope,
                                    publication: WorldPublicationRef, operations: SqliteOperationStore) -> None:
    await world.compare_append(read, publication, publication)  # EXPECT: reportArgumentType
    await operations.claim_publication(OperationKind.SNAPSHOT_APPLY, "op", preparation_fingerprint="a" * 64, request_fingerprint="b" * 64)  # EXPECT: reportCallIssue


from app.db.database import Database
from app.db.repositories.sqlite.snapshotCore.commitScope import SqlitePublicationCommitStore
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.shared.capabilities.scopeRegistry import SqliteScopeRegistry
from app.db.models.snapshotCore.publicationRows import WorldPublicationRow


async def invalid_shared_capability(access: ScopedSqliteAccess, registry: SqliteScopeRegistry,
                                   read: CommitReadScope, row: WorldPublicationRow, db: Database) -> None:
    await access.insert(read, row)  # EXPECT: reportArgumentType
    registry.operation_id(read)  # EXPECT: reportArgumentType
    SqlitePublicationCommitStore(db, registry)  # EXPECT: reportCallIssue


from app.application.worldSnapshot.validation.receiptProvenance import validate_receipt_provenance
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.db.repositories.sqlite.snapshotCore.history.rowProjection import encode_history_row, decode_history_row
from app.dataModel.worldSnapshot.metadata.envelope import PlayerSnapshotMetadata


def invalid_history_projection(metadata: WorldSnapshotMetadata, player: PlayerSnapshotMetadata,
                               receipt: SectionApplyReceipt, publication: WorldPublicationRef,
                               codec: SnapshotEnvelopeCodec) -> None:
    validate_receipt_provenance(metadata, [receipt], None, metadata.operation_id)  # EXPECT: reportArgumentType
    encode_history_row(player, player, codec)  # EXPECT: reportArgumentType
    decode_history_row({}, publication, codec)  # EXPECT: reportArgumentType


from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled


def invalid_cancellation_reason(diagnostic: FieldPathError) -> None:
    OperationCancelled(operation_id="op", reason="requested")  # EXPECT: reportArgumentType
    OperationCancelled(operation_id="op", reason=diagnostic)  # EXPECT: reportArgumentType


from app.dataModel.artifacts.lifecycle.gc import GcReport


def invalid_gc_failure(diagnostic: FieldPathError) -> None:
    GcReport(deleted=(), retained=(), failed=(diagnostic,))  # EXPECT: reportArgumentType

# The bound also rejects headerless native payloads.
invalid_section = DomainSection[ArtifactRef]  # EXPECT: reportInvalidTypeArguments

from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.dataModel.patch.request.assembly import PatchSetAssemblyInput
from app.dataModel.patch.request.patchSetData import PatchSetData
from tests.snapshotCore.support.fakeSection import FakeAssemblyInput, FakePatchSet


def invalid_assembly(parent: PatchSetData[FakeSection],
                     foreign: PatchSetAssemblyInput[DomainSection[HeaderOnlyPatch]]) -> None:
    assembler = PatchSetAssembler[FakeAssemblyInput, FakePatchSet](FakeAssemblyInput, FakePatchSet)
    assembler.assemble(parent)  # EXPECT: reportArgumentType
    assembler.assemble(foreign)  # EXPECT: reportArgumentType
    PatchSetAssembler[FakeAssemblyInput, FakePatchSet](FakeAssemblyInput, PatchSet[DomainSection[HeaderOnlyPatch]])  # EXPECT: reportArgumentType


from app.dataModel.worldSnapshot.metadata.metadataRelationDetails import ForeignHistoryDetails, NoopStateDetails
from app.dataModel.worldSnapshot.metadata.metadataIssues import SnapshotMetadataRelationIssue, SnapshotMetadataCode


def invalid_metadata_details(history: SectionHistoryRef, state: SectionStateRef) -> None:
    ForeignHistoryDetails(code=SnapshotMetadataCode.FOREIGN_HISTORY, section_index=0, history_index=0, history_ref=state)  # EXPECT: reportArgumentType
    NoopStateDetails(code=SnapshotMetadataCode.NOOP_STATE, section_index=0, state_index=0, state_ref=history)  # EXPECT: reportArgumentType
    ForeignHistoryDetails(code=SnapshotMetadataCode.NOOP_STATE, section_index=0, history_index=0, history_ref=history)  # EXPECT: reportArgumentType
    SnapshotMetadataRelationIssue(details=history, message="bad")  # EXPECT: reportArgumentType

from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind
from app.dataModel.artifacts.lifecycle.gc import ArtifactStorageEventKind
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.application.worldSnapshot.contracts.commitScope import CommitScope


async def wrong_holder_event(access: ScopedSqliteAccess, scope: CommitScope, row: ArtifactHolderEventRow,
                             foreign: ArtifactStorageEventKind) -> None:
    await SqliteArtifactHolderEvents.append(access, scope, row, "acquire")  # EXPECT: reportArgumentType
    await SqliteArtifactHolderEvents.append(access, scope, row, foreign)  # EXPECT: reportArgumentType
    ArtifactHolderEventRow("e", "a", "operation", "op", 1, None, None, None, None, 1, "acquire")  # EXPECT: reportArgumentType
    ArtifactHolderEventRow("e", "a", "operation", "op", 1, None, None, None, None, 1, foreign)  # EXPECT: reportArgumentType


from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
from tests.snapshotCore.support.fixtures import SnapshotTestBundle
from tests.snapshotCore.support.publicApply import HandlerMode, compose


async def wrong_composition(bundle: SnapshotTestBundle, expected: WorldPublicationRef, foreign: FakePatchSet,
                            context: SnapshotValidationContext[FakeSection]) -> None:
    service, request, handlers = await compose(bundle, expected)
    await service.apply(foreign)  # EXPECT: reportArgumentType
    context.admitted_sections.assert_bound(request, context.read_scope)  # EXPECT: reportArgumentType
    await compose(bundle, expected, mode="typo")  # EXPECT: reportArgumentType
    handlers[0].calls.append(HandlerMode.SUCCESS)  # EXPECT: reportArgumentType

from app.application.patch.registry.sectionRegistry import BoundSectionHandler
from tests.snapshotCore.support.publicApply import PublicTestSections


async def unrelated_dispatch_context(bound: BoundSectionHandler[FakeTargetIssue], foreign: FakeSection,
                                     validation: SnapshotValidationContext[PublicTestSections],
                                     apply: SnapshotApplyContext[PublicTestSections]) -> None:
    await bound.validate(foreign, validation)  # EXPECT: reportArgumentType
    await bound.apply(foreign, apply)  # EXPECT: reportArgumentType
    await bound._validate(foreign, validation)  # EXPECT: reportArgumentType
    await bound._apply(foreign, apply)  # EXPECT: reportArgumentType


class SingleModelContextHandler(DomainSectionHandler[FakeSection, FakeTargetIssue]):
    async def validate(self, section: FakeSection, context: SnapshotValidationContext[FakeSection]) -> FakeSectionRefused:  # EXPECT: reportIncompatibleMethodOverride
        raise NotImplementedError

    async def apply(self, section: FakeSection, context: SnapshotApplyContext[FakeSection]) -> SectionApplyReceipt:  # EXPECT: reportIncompatibleMethodOverride
        raise NotImplementedError


from typing import Never
from app.application.patch.contracts.assembly import IPatchSetAssembly
from app.application.engine.contracts.nodeContract import NodeContract
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError
from app.composition.snapshotTime.nodeContracts import TimeWriteChangesInput, TimeWriteChangesState
from tests.lifecycle.support.timeLifecycleContracts import (
    TimeLifecycleAssemblyInput, TimeLifecyclePatchSet, TimeLifecycleSection, TimeLifecycleSnapshotApplyResult,
    TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, TimeLifecycleWriteState, TimeLifecycleWriteOutput,
)


async def invalid_mixed_operands(assembly: IPatchSetAssembly[TimeLifecycleAssemblyInput, TimeLifecyclePatchSet],
        snapshot: IWorldSnapshotApply[TimeLifecycleSection, TimeLifecycleSnapshotApplyResult],
        q: TimeLifecycleAssemblyInput, p: TimeLifecyclePatchSet, foreign: FakeTargetIssue,
        request: TimeWriteChangesInput, state: TimeWriteChangesState) -> TimeLifecycleWriteState:
    assembly.assemble(p)  # EXPECT: reportArgumentType
    await snapshot.apply(q)  # EXPECT: reportArgumentType
    TimeLifecycleWriteState(request=request, stage="prepare")  # EXPECT: reportArgumentType
    TimeLifecycleSnapshotApplyResult(category=SnapshotApplyOutcomeKind.REJECTED, operation_id="op", request_fingerprint="a" * 64, committed=None, diagnostics=(foreign,))  # EXPECT: reportArgumentType
    return state  # EXPECT: reportReturnType


def invalid_mixed_binding(value: PublicationResultBinding[MockSnapshotApplyResult]) -> PublicationResultBinding[TimeLifecycleSnapshotApplyResult]:
    return value  # EXPECT: reportReturnType


def invalid_mixed_terminal(value: MockSnapshotApplyResult) -> None:
    TimeLifecycleWriteOutput(value=value)  # EXPECT: reportArgumentType


def invalid_mixed_never(contract: NodeContract[TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, Never]) -> None:
    NodeContract[TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, Never](input_type=contract.input_type, output_type=contract.output_type, contract_id=contract.contract_id, version=contract.version, reads=(), calls=(), error_types=(SnapshotPublicNodeError,))  # EXPECT: reportArgumentType
