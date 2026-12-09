"""Public apply composition with actual staged bytes and metadata retention."""
from app.application.patch.contracts.sectionHandler import SectionContract
from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier
from app.application.worldSnapshot.service.worldSnapshotService import WorldSnapshotService
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.patch.sections.section import DomainSection, SectionHeader
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.dataModel.patch.registry.sectionMetadata import PatchSectionRegistry
from app.dataModel.registryKey import RegistryKey
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef
from app.dataModel.worldSnapshot.sections.retention import SectionHistoryRetention
from app.db.repositories.sqlite.snapshotCore.expectedContext import SqliteSnapshotExpectedContext
from tests.snapshotCore.support.fakeSection import (
    FakeSection, FakePatch, FakePatchSet, FakeTarget, FakeChange, FakePrepared,
    FakeTargetIssue, FakeSectionRefused, FakeSectionCodec, FAKE_SECTION_SCHEMA,
)
from tests.snapshotCore.support.publicApply import HandlerMode, PublicTestHandler
from tests.snapshotCore.support.fixtures import SnapshotTestBundle
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from tests.snapshotCore.storage.artifacts.test_staging import SqliteBlobFixture


class ArtifactHandler(PublicTestHandler[FakeSection]):
    async def apply[AttemptSection: DomainSection](self, section: FakeSection, context: SnapshotApplyContext[AttemptSection]) -> SectionApplyReceipt | FakeSectionRefused:
        result = await super().apply(section, context)
        if isinstance(result, FakeSectionRefused):
            return result
        refs = tuple(dict.fromkeys(ref for patch in section.patches for ref in patch.header.artifacts))
        return SectionApplyReceipt(section_key=result.section_key, states=(), changed=(), history=(
            SectionHistoryRetention(history=SectionHistoryRef(snapshot=context.world_snapshot,
                section_key=section.header.key, format_version=1), artifacts=refs),))


async def compose_artifacts(bundle: SnapshotTestBundle, expected: WorldPublicationRef, *,
                            operation: str = "artifact-apply", turn: int = 1,
                            refs: tuple[ArtifactRef, ...] | None = None, mode: HandlerMode = HandlerMode.SUCCESS,
                            patch_count: int = 1,
                            ) -> tuple[WorldSnapshotService[FakeSection, FakeTargetIssue, SnapshotTestResult],
                                       FakePatchSet, ArtifactHandler, SqliteBlobFixture, OperationLeaseRef]:
    _, commits, world, players, history, operations = bundle
    artifacts = SqliteBlobFixture(bundle)
    lease = await artifacts.service.open_operation(operation, "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
    if refs is None:
        refs = (await artifacts.stager.stage(lease, b"public apply artifact"),)
        staged = refs
    else:
        staged = ()
    await artifacts.service.finish_preparation(lease, staged)
    key = RegistryKey[PatchSectionRegistry]("artifact-test")
    contract = SectionContract(key=key, section_model=FakeSection,
        supported_versions=frozenset({1}), manifest=FAKE_SECTION_SCHEMA)
    handler = ArtifactHandler(contract, world._access, mode)
    registry = SectionRegistry(FakeSectionRefused)
    registry.register(contract, handler, FakeSectionCodec(contract))
    request = FakePatchSet(format_version=1, operation_id=operation, preparation_fingerprint="a" * 64,
        world_uid="w1", timeline_id="t1", turn_id=turn, expected_world=expected, expected_players=(),
        sections=(FakeSection(header=SectionHeader(key=key, format_version=1, depends_on=()), patches=tuple(
            FakePatch(header=PatchHeader(ref=PatchRef(operation_id=operation, section_key=key, ordinal=index),
                format_version=1, depends_on=(), artifacts=refs), target=FakeTarget(name="target"),
                change=FakeChange(amount=1), prepared=FakePrepared(values=())) for index in range(patch_count))),))
    steps = SnapshotAttemptSteps(registry, world, players, history,
        publication_binding=operations.result_binding, operations=operations,
        request_codec=PatchSetCodec(registry, FakePatchSet))
    service = WorldSnapshotService(steps, commits=commits, holders=artifacts.holders,
        verification=SnapshotArtifactVerifier(artifacts.service),
        expected_context=SqliteSnapshotExpectedContext(world, players, history))
    return service, request, handler, artifacts, lease
