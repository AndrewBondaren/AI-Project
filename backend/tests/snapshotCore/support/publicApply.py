"""Isolated artifact-free public apply composition, never a production binding."""
from enum import StrEnum
from typing import Self
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from tests.snapshotCore.support.fixtures import SnapshotTestBundle
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult
from pydantic import model_validator
from app.application.patch.contracts.sectionHandler import SectionContract, DomainSectionHandler
from app.application.patch.contracts.sectionCodec import SectionCodec
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
from app.application.worldSnapshot.service.worldSnapshotService import WorldSnapshotService
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier
from app.dataModel.patch.sections.section import DomainSection, SectionHeader
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.patch.results.sectionResult import SectionAccepted, SectionApplyReceipt
from app.dataModel.patch.results.sectionResult import SectionValidation
from app.dataModel.patch.values import FormatVersion
from app.dataModel.patch.registry.sectionMetadata import PatchSectionRegistry
from app.dataModel.registryKey import RegistryKey
from app.application.worldSnapshot.contracts.context import SnapshotValidationContext, SnapshotApplyContext
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceBinding
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.dataModel.encoding.schemaManifest import CanonicalSchemaManifest, RegisteredTypeEntry, CanonicalTypeKind
from app.encoding.canonicalCodec import encode, decode, merge_manifests
from app.db.models.snapshotCore.operationRows import PublicationOperationRow
from app.db.repositories.sqlite.snapshotCore.expectedContext import SqliteSnapshotExpectedContext
from tests.snapshotCore.support.fakeSection import FakePatch, FakeTarget, FakeChange, FakePrepared, FakeTargetIssue, FakeSectionRefused, FAKE_SECTION_SCHEMA
from tests.snapshotCore.support.diagnostics import target_issue
from tests.snapshotCore.support.artifactFixtures import preparing, close_preparation
from tests.snapshotCore.storage.artifacts.test_staging import SqliteBlobFixture


class ArtifactFreePatch(FakePatch):
    @model_validator(mode="after")
    def artifact_free(self) -> Self:
        if self.header.artifacts:
            raise ValueError("this isolated composition does not admit input artifact refs")
        return self


class ArtifactFreeSection(DomainSection[ArtifactFreePatch]):
    pass


class SecondArtifactFreeSection(DomainSection[ArtifactFreePatch]):
    pass


type PublicTestSections = ArtifactFreeSection | SecondArtifactFreeSection


class ArtifactFreePatchSet(PatchSet[PublicTestSections]):
    pass


SCHEMA = merge_manifests(FAKE_SECTION_SCHEMA, CanonicalSchemaManifest(entries=(
    RegisteredTypeEntry(type_id=90091, python_type=ArtifactFreePatch, kind=CanonicalTypeKind.RECORD),
    RegisteredTypeEntry(type_id=90092, python_type=ArtifactFreeSection, kind=CanonicalTypeKind.RECORD),
    RegisteredTypeEntry(type_id=90093, python_type=SecondArtifactFreeSection, kind=CanonicalTypeKind.RECORD),
)))


class PublicTestCodec[S: DomainSection](SectionCodec[S]):
    def __init__(self, contract: SectionContract[S]) -> None:
        self._contract = contract

    @property
    def contract(self) -> SectionContract[S]:
        return self._contract

    def encode(self, section: S) -> bytes:
        return encode(section, SCHEMA)

    def decode(self, payload: bytes, version: FormatVersion) -> S:
        return decode(payload, self._contract.section_model, SCHEMA)


class HandlerMode(StrEnum):
    SUCCESS = "success"
    VALIDATE_REFUSE = "validate_refuse"
    APPLY_REFUSE = "apply_refuse"
    RECEIPT_FAULT = "receipt_fault"


class HandlerStage(StrEnum):
    VALIDATE = "validate"
    APPLY = "apply"


class PublicTestHandler[S: DomainSection](DomainSectionHandler[S, FakeTargetIssue]):
    def __init__(self, contract: SectionContract[S], access: ScopedSqliteAccess, mode: HandlerMode) -> None:
        self._contract, self.access, self.mode = contract, access, HandlerMode(mode)
        self.calls: list[HandlerStage] = []
        self.sources: tuple[SectionSourceBinding, ...] = ()

    @property
    def contract(self) -> SectionContract[S]:
        return self._contract

    @property
    def refusal_model(self) -> type[FakeSectionRefused]:
        return FakeSectionRefused

    async def validate[AttemptSection: DomainSection](self, section: S, context: SnapshotValidationContext[AttemptSection]) -> SectionValidation[FakeTargetIssue]:
        self.calls.append(HandlerStage.VALIDATE)
        self.sources = context.section_sources
        if self.mode is HandlerMode.VALIDATE_REFUSE:
            return FakeSectionRefused(category=SnapshotApplyOutcomeKind.REJECTED, diagnostics=(target_issue("refused"),))
        return SectionAccepted()

    async def apply[AttemptSection: DomainSection](self, section: S, context: SnapshotApplyContext[AttemptSection]) -> SectionApplyReceipt | FakeSectionRefused:
        self.calls.append(HandlerStage.APPLY)
        await self.access.insert(context.scope, PublicationOperationRow(
            "effect-" + context.validation.operation_id + "-" + str(section.header.key),
            context.validation.expected_world.world_uid, "snapshot_apply", "a"*64))
        if self.mode is HandlerMode.APPLY_REFUSE:
            return FakeSectionRefused(category=SnapshotApplyOutcomeKind.CONFLICT, diagnostics=(target_issue("refused"),))
        return SectionApplyReceipt(section_key=RegistryKey[PatchSectionRegistry]("wrong") if self.mode is HandlerMode.RECEIPT_FAULT else section.header.key,
                                   states=(), history=(), changed=())


async def compose(bundle: SnapshotTestBundle, expected: WorldPublicationRef, *, operation: str = "candidate",
                  turn: int = 1, mode: HandlerMode = HandlerMode.SUCCESS, source_required: bool = False,
                  ) -> tuple[WorldSnapshotService[PublicTestSections, FakeTargetIssue, SnapshotTestResult],
                             ArtifactFreePatchSet, list[PublicTestHandler[PublicTestSections]]]:
    _, commits, world, players, history, operations = bundle
    artifacts = SqliteBlobFixture(bundle)
    lease = await preparing(bundle, operation)
    await close_preparation(bundle, lease, ready=True)
    registry = SectionRegistry(FakeSectionRefused)
    sections: list[PublicTestSections] = []
    handlers: list[PublicTestHandler[PublicTestSections]] = []
    for name, model in (("first", ArtifactFreeSection), ("second", SecondArtifactFreeSection)):
        key = RegistryKey[PatchSectionRegistry](name)
        contract: SectionContract[PublicTestSections] = SectionContract(key=key, section_model=model,
                                  supported_versions=frozenset({1}), manifest=SCHEMA)
        handler = PublicTestHandler(contract, world._access, mode if key == "first" else HandlerMode.SUCCESS)
        registry.register(contract, handler, PublicTestCodec(contract))
        handlers.append(handler)
        sections.append(model(header=SectionHeader(key=key, format_version=1, depends_on=()),
            patches=(ArtifactFreePatch(header=PatchHeader(ref=PatchRef(operation_id=operation, section_key=key, ordinal=0),
                format_version=1, depends_on=(), artifacts=()), target=FakeTarget(name="target"),
                change=FakeChange(amount=1), prepared=FakePrepared(values=())),)))
    request = ArtifactFreePatchSet(format_version=1, operation_id=operation, preparation_fingerprint="a"*64,
        world_uid="w1", timeline_id="t1", turn_id=turn, expected_world=expected, expected_players=(), sections=tuple(sections))
    steps = SnapshotAttemptSteps(registry, world, players, history, publication_binding=operations.result_binding,
        operations=operations, request_codec=PatchSetCodec(registry, ArtifactFreePatchSet),
        source_required_keys=(RegistryKey[PatchSectionRegistry]("first"),) if source_required else (), exact_publications=world)
    service = WorldSnapshotService(steps, commits=commits, holders=artifacts.holders,
        verification=SnapshotArtifactVerifier(artifacts.service), expected_context=SqliteSnapshotExpectedContext(world, players, history))
    return service, request, handlers
