"""Closed Time public-apply fixture using real publication/artifact adapters."""

from app.application.artifacts.lifecycle.artifactGc import ArtifactGarbageCollector
from app.application.artifacts.logging.artifactLog import ArtifactLifecycleLog
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.artifactReservationVerifier import ArtifactReservationVerifier
from app.application.artifacts.staging.artifactStaging import ArtifactStagingService
from app.application.patch.contracts.sectionHandler import SectionContract
from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.publication.contracts.resultBinding import PublicationResultBinding
from app.application.publication.service.operationLedger import OperationLedger
from app.application.time.encoding.manifest import TIME_SECTION_SCHEMA
from app.application.time.encoding.sectionCodec import TimeSectionCodec
from app.application.time.integration.refusalValidator import TimeRefusalValidator
from app.application.time.integration.snapshotHandler import TimeSectionHandler
from app.application.time.storage.acceptedStateReader import TimeAcceptedStateReader
from app.application.time.storage.statePort import ITimeCommitBinding
from app.application.time.storage.commitBinding import TimeCommitBinding
from app.application.time.encoding.historyCodec import TimeHistoryCodec
from app.db.repositories.sqlite.time.stateStore import SqliteTimeStateStore
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier
from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
from app.application.worldSnapshot.service.worldSnapshotService import WorldSnapshotService
from app.composition.snapshotTime.binding import build_time_snapshot_binding
from app.composition.snapshotTime.contracts import TimePatchSet, TimeSnapshotApplyResult
from app.composition.snapshotTime.manifest import TIME_SNAPSHOT_SCHEMA
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.encoding.decodeLimits import DecodeLimits
from app.dataModel.time.changes.section import TimeAdvanceSection
from app.dataModel.time.results.commit import TimeCommitRelationIssue
from app.dataModel.time.results.refusal import TimeSectionRefused
from app.dataModel.time.storage.state import CLOCK_SECTION
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.artifacts.holderStore import SqliteArtifactHolders
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.db.repositories.sqlite.artifacts.writerClaims import SqliteArtifactWriterClaims
from app.db.repositories.sqlite.snapshotCore.commitScope import SqlitePublicationCommitStore
from app.db.repositories.sqlite.snapshotCore.expectedContext import SqliteSnapshotExpectedContext
from app.db.repositories.sqlite.snapshotCore.history.snapshotHistoryStore import SqliteSnapshotHistoryStore
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore
from app.db.repositories.sqlite.snapshotCore.operations.publicationEvidence import SqlitePublicationEvidence
from app.db.repositories.sqlite.snapshotCore.operations.terminalCodec import StoredTerminalCodec
from app.db.repositories.sqlite.snapshotCore.publications.playerPublicationStore import SqlitePlayerPublicationStore
from app.db.repositories.sqlite.snapshotCore.publications.worldPublicationStore import SqliteWorldPublicationStore
from app.db.repositories.sqlite.timeStateReader import SqliteTimeStateReader


# Test resource budgets, not a production configuration/default.
TIME_TEST_BINDING = build_time_snapshot_binding(publication_binding=PublicationResultBinding(
    result_model=TimeSnapshotApplyResult, snapshot_format_version=1, manifest=TIME_SNAPSHOT_SCHEMA,
    record_model=OperationRecord[TimeSnapshotApplyResult],
    limits=DecodeLimits(max_bytes=100000, max_nodes=10000, max_depth=100, max_items=1000),
)).publication_binding


def make_time_apply(commits: SqlitePublicationCommitStore, world: SqliteWorldPublicationStore,
                    players: SqlitePlayerPublicationStore, history: SqliteSnapshotHistoryStore,
                    time_binding: ITimeCommitBinding | None = None) -> tuple[
                        WorldSnapshotService[TimeAdvanceSection, TimeCommitRelationIssue, TimeSnapshotApplyResult],
                        SqliteOperationStore[TimeSnapshotApplyResult]]:
    service, operations, _ = make_time_apply_graph(commits, world, players, history, time_binding)
    return service, operations


def make_time_apply_graph(commits: SqlitePublicationCommitStore, world: SqliteWorldPublicationStore,
                          players: SqlitePlayerPublicationStore, history: SqliteSnapshotHistoryStore,
                          time_binding: ITimeCommitBinding | None = None) -> tuple[
                              WorldSnapshotService[TimeAdvanceSection, TimeCommitRelationIssue, TimeSnapshotApplyResult],
                              SqliteOperationStore[TimeSnapshotApplyResult], ArtifactStagingService[TimeSnapshotApplyResult]]:
    """Expose the same staging graph used by apply; readiness is an explicit caller action."""
    access = world._access
    drain, claims = SqliteStageExecutionDrain(access), SqliteArtifactWriterClaims(access)
    artifacts = SqliteOperationArtifacts(access)
    operations = SqliteOperationStore(commits, access, StoredTerminalCodec(binding=TIME_TEST_BINDING),
        SqlitePublicationEvidence[TimeSnapshotApplyResult](commits, world, players, access), artifacts,
        record_model=TIME_TEST_BINDING.record_model, writer_claims=claims, stage_drain=drain)
    scopes = SqliteArtifactScope(commits, access)
    catalog = SqliteArtifactCatalog(scopes, operations, artifacts, writer_claims=claims)
    holders = SqliteArtifactHolders(scopes, operations, artifacts, history, stage_drain=drain)
    leases = SqliteArtifactLeases(scopes, operations, artifacts, stage_drain=drain)
    formats, log = ArtifactFormatRegistryBinding(), ArtifactLifecycleLog()
    staging = ArtifactStagingService(formats, catalog, leases, holders,
        ArtifactGarbageCollector(formats, catalog, holders, log), OperationLedger(operations, leases), log,
        verifier=ArtifactReservationVerifier(formats, leases))
    contract = SectionContract(key=CLOCK_SECTION, section_model=TimeAdvanceSection,
        supported_versions=frozenset({1}), manifest=TIME_SECTION_SCHEMA)
    reader = TimeAcceptedStateReader(SqliteTimeStateReader(access))
    if time_binding is None:
        time_binding = TimeCommitBinding(reader, SqliteTimeStateStore(access, TimeHistoryCodec(TIME_TEST_BINDING.limits)))
    handler = TimeSectionHandler(contract, reader, time_binding, TimeRefusalValidator())
    registry = SectionRegistry(TimeSectionRefused)
    registry.register(contract, handler, TimeSectionCodec(contract))
    steps = SnapshotAttemptSteps(registry, world, players, history,
        publication_binding=TIME_TEST_BINDING, operations=operations,
        request_codec=PatchSetCodec(registry, TimePatchSet), source_required_keys=(CLOCK_SECTION,), exact_publications=world)
    service = WorldSnapshotService(steps, commits=commits, holders=holders,
        verification=SnapshotArtifactVerifier(staging), expected_context=SqliteSnapshotExpectedContext(world, players, history))
    return service, operations, staging
