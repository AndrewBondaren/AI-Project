"""One SQLite graph for the accepted test-only mixed publication."""
from app.application.artifacts.lifecycle.artifactGc import ArtifactGarbageCollector
from app.application.artifacts.logging.artifactLog import ArtifactLifecycleLog
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.artifactReservationVerifier import ArtifactReservationVerifier
from app.application.artifacts.staging.artifactStaging import ArtifactStagingService
from app.application.publication.service.operationLedger import OperationLedger
from app.application.publication.contracts.resultBinding import PublicationResultBinding
from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.application.patch.contracts.sectionHandler import SectionContract
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.lifecycle.publication.sectionHandler import LifecycleSectionHandler
from app.application.lifecycle.publication.sectionCodec import LifecycleSectionCodec
from app.application.time.encoding.manifest import TIME_SECTION_SCHEMA
from app.application.time.encoding.sectionCodec import TimeSectionCodec
from app.application.time.encoding.historyCodec import TimeHistoryCodec
from app.application.time.integration.refusalValidator import TimeRefusalValidator
from app.application.time.integration.snapshotHandler import TimeSectionHandler
from app.application.time.storage.acceptedStateReader import TimeAcceptedStateReader
from app.application.time.storage.commitBinding import TimeCommitBinding
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier
from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
from app.application.worldSnapshot.service.worldSnapshotService import WorldSnapshotService
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.encoding.decodeLimits import DecodeLimits
from app.dataModel.time.changes.section import TimeAdvanceSection
from app.dataModel.time.storage.state import CLOCK_SECTION
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.catalogStore import SqliteArtifactCatalog
from app.db.repositories.sqlite.artifacts.holderStore import SqliteArtifactHolders
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.db.repositories.sqlite.artifacts.writerClaims import SqliteArtifactWriterClaims
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore
from app.db.repositories.sqlite.snapshotCore.operations.publicationEvidence import SqlitePublicationEvidence
from app.db.repositories.sqlite.snapshotCore.operations.terminalCodec import StoredTerminalCodec
from app.db.repositories.sqlite.snapshotCore.expectedContext import SqliteSnapshotExpectedContext
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.time.stateStore import SqliteTimeStateStore
from app.db.repositories.sqlite.timeStateReader import SqliteTimeStateReader
from tests.snapshotCore.support.fixtures import SnapshotTestBundle
from tests.lifecycle.support.snapshotContracts import MockLifecycleSectionRefused
from tests.lifecycle.support.manifest import MOCK_NATIVE_MANIFEST
from tests.lifecycle.support.domainSections import TestDomainSectionA
from tests.lifecycle.support.subjectParticipant import MockSubjectHandlerA
from tests.lifecycle.support.subjectCodec import MockSubjectCodec
from tests.lifecycle.support.evidenceBinding import MockLifecycleEvidenceBinding
from tests.lifecycle.support.sqliteParticipants import SqliteMockRows, SqliteMockSubject, SqliteMockLifecycle
from tests.lifecycle.support.timeLifecycleContracts import (
    TimeLifecycleAssemblyInput, TimeLifecyclePatchSet, TimeLifecycleSection,
    TimeLifecycleDiagnostic, TimeLifecycleSectionRefused, TimeLifecycleSnapshotApplyResult,
)
from tests.lifecycle.support.timeLifecycleManifest import TIME_LIFECYCLE_MANIFEST
from tests.lifecycle.test_section import section_binding


BINDING = PublicationResultBinding(result_model=TimeLifecycleSnapshotApplyResult, snapshot_format_version=1,
    record_model=OperationRecord[TimeLifecycleSnapshotApplyResult], manifest=TIME_LIFECYCLE_MANIFEST,
    limits=DecodeLimits(max_bytes=1000000, max_nodes=100000, max_depth=100, max_items=10000))


class SqliteTimeLifecycleComposition:
    def __init__(self, bundle: SnapshotTestBundle, access: ScopedSqliteAccess) -> None:
        _, commits, world, players, history, _ = bundle
        self.commits = commits
        drain, claims = SqliteStageExecutionDrain(access), SqliteArtifactWriterClaims(access)
        artifacts = SqliteOperationArtifacts(access)
        self.terminal_codec = StoredTerminalCodec(binding=BINDING)
        self.operations = SqliteOperationStore(commits, access, self.terminal_codec,
            SqlitePublicationEvidence[TimeLifecycleSnapshotApplyResult](commits, world, players, access), artifacts,
            record_model=BINDING.record_model, writer_claims=claims, stage_drain=drain)
        scopes = SqliteArtifactScope(commits, access)
        catalog = SqliteArtifactCatalog(scopes, self.operations, artifacts, writer_claims=claims)
        holders = SqliteArtifactHolders(scopes, self.operations, artifacts, history, stage_drain=drain)
        leases = SqliteArtifactLeases(scopes, self.operations, artifacts, stage_drain=drain)
        formats, log = ArtifactFormatRegistryBinding(), ArtifactLifecycleLog()
        self.staging = ArtifactStagingService(formats, catalog, leases, holders,
            ArtifactGarbageCollector(formats, catalog, holders, log), OperationLedger(self.operations, leases), log,
            verifier=ArtifactReservationVerifier(formats, leases))
        self.rows = SqliteMockRows(access)
        self.subject, self.lifecycle = SqliteMockSubject(self.rows), SqliteMockLifecycle(self.rows)
        self.registry = SectionRegistry(TimeLifecycleSectionRefused)
        subject_contract = SectionContract(key=TestDomainSectionA.KEY, section_model=TestDomainSectionA,
            supported_versions=frozenset({2}), manifest=MOCK_NATIVE_MANIFEST)
        self.registry.register(subject_contract, MockSubjectHandlerA(subject_contract, self.subject), MockSubjectCodec(subject_contract))
        self.lifecycle_binding = section_binding()
        lifecycle_contract = self.lifecycle_binding.section_contract
        self.lifecycle_handler = LifecycleSectionHandler(contract=lifecycle_contract, refusal_model=MockLifecycleSectionRefused,
            accepted_reader=self.lifecycle, current_reader=self.lifecycle, writer_binding=self.lifecycle,
            evidence_binding=MockLifecycleEvidenceBinding())
        self.registry.register(lifecycle_contract, self.lifecycle_handler, LifecycleSectionCodec(lifecycle_contract))
        time_contract = SectionContract(key=CLOCK_SECTION, section_model=TimeAdvanceSection,
            supported_versions=frozenset({1}), manifest=TIME_SECTION_SCHEMA)
        reader = TimeAcceptedStateReader(SqliteTimeStateReader(access))
        self.time_reader = reader
        self.time_store = SqliteTimeStateStore(access, TimeHistoryCodec(BINDING.limits))
        self.time_binding = TimeCommitBinding(reader, self.time_store)
        self.time_handler = TimeSectionHandler(time_contract, reader, self.time_binding, TimeRefusalValidator())
        self.registry.register(time_contract, self.time_handler, TimeSectionCodec(time_contract))
        self.codec = PatchSetCodec(self.registry, TimeLifecyclePatchSet)
        self.assembler = PatchSetAssembler(TimeLifecycleAssemblyInput, TimeLifecyclePatchSet)
        steps: SnapshotAttemptSteps[TimeLifecycleSection, TimeLifecycleDiagnostic, TimeLifecycleSnapshotApplyResult] = SnapshotAttemptSteps(
            self.registry, world, players, history, publication_binding=BINDING, operations=self.operations,
            request_codec=self.codec, source_required_keys=(CLOCK_SECTION,), exact_publications=world)
        self.service = WorldSnapshotService(steps, commits=commits, holders=holders,
            verification=SnapshotArtifactVerifier(self.staging), expected_context=SqliteSnapshotExpectedContext(world, players, history))

    async def prepare_operation(self, operation_id: str = "publish") -> None:
        async with self.commits.transaction("test-schema") as scope:
            await self.rows.initialize(scope)
        lease = await self.staging.open_operation(operation_id, "w1", OperationKind.SNAPSHOT_APPLY, "c" * 64)
        await self.staging.finish_preparation(lease, ())
