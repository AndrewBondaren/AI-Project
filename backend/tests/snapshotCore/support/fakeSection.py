"""Test-only domain contracts; never registered in production."""

from pydantic import BaseModel, ConfigDict
from enum import StrEnum
from app.dataModel.validation.diagnostics.fieldPathError import FieldPathError
from app.dataModel.patch.results.sectionResult import SectionRefused
from app.encoding.canonicalCodec import CanonicalEncodingError, encode, decode, merge_manifests
from app.application.patch.encoding.coreManifest import PATCH_CORE_SCHEMA
from app.dataModel.encoding.schemaManifest import CanonicalSchemaManifest, RegisteredTypeEntry, CanonicalTypeKind
from app.application.patch.contracts.sectionCodec import SectionCodec
from app.application.patch.contracts.sectionHandler import DomainSectionHandler, SectionContract
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext, SnapshotValidationContext
from app.dataModel.patch.changes.patchData import PatchData
from app.dataModel.patch.results.sectionResult import SectionAccepted, SectionApplyReceipt, SectionValidation
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.patch.values import FormatVersion
from app.dataModel.patch.request.assembly import PatchSetAssemblyInput
from app.dataModel.patch.request.patchSet import PatchSet


class FakeTarget(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, revalidate_instances="always")
    name: str


class FakeChange(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, revalidate_instances="always")
    amount: int


class FakePrepared(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, revalidate_instances="always")
    values: tuple[int, ...]


class HeaderOnlyPatch(PatchData):
    pass


class FakePatch(PatchData):
    target: FakeTarget
    change: FakeChange
    prepared: FakePrepared


class FakeSection(DomainSection[FakePatch]):
    pass


class FakeAssemblyInput(PatchSetAssemblyInput[FakeSection]):
    pass


class FakePatchSet(PatchSet[FakeSection]):
    pass


FAKE_SECTION_SCHEMA = merge_manifests(PATCH_CORE_SCHEMA, CanonicalSchemaManifest(entries=tuple(
    RegisteredTypeEntry(type_id=identity, python_type=owner, kind=CanonicalTypeKind.RECORD)
    for identity, owner in ((90001, FakeSection), (90002, FakeTarget), (90003, FakeChange),
                            (90004, FakePrepared), (90005, FakePatch))
)))


class FakeTargetCode(StrEnum):
    INVALID_NAME = "invalid_name"


class FakeTargetIssue(FieldPathError[FakeTargetCode]):
    pass


class FakeSectionRefused(SectionRefused[FakeTargetIssue]):
    pass


class FakeSectionHandler(DomainSectionHandler[FakeSection, FakeTargetIssue]):
    def __init__(self, contract: SectionContract[FakeSection]) -> None:
        self._contract = contract
        self.calls: list[str] = []

    @property
    def contract(self) -> SectionContract[FakeSection]:
        return self._contract

    @property
    def refusal_model(self) -> type[FakeSectionRefused]:
        return FakeSectionRefused

    async def validate[AttemptSection: DomainSection](self, section: FakeSection, context: SnapshotValidationContext[AttemptSection]) -> SectionValidation[FakeTargetIssue]:
        self.calls.append("validate")
        return SectionAccepted()

    async def apply[AttemptSection: DomainSection](self, section: FakeSection, context: SnapshotApplyContext[AttemptSection]) -> SectionApplyReceipt:
        self.calls.append("apply")
        return SectionApplyReceipt(section_key=section.header.key, states=(), history=(),
                                   changed=())

class FakeSectionCodec(SectionCodec[FakeSection]):
    def __init__(self, contract: SectionContract[FakeSection]) -> None:
        self._contract = contract
        self.calls: list[str] = []

    @property
    def contract(self) -> SectionContract[FakeSection]:
        return self._contract

    def encode(self, section: FakeSection) -> bytes:
        self.calls.append("encode")
        return encode(section, self.contract.manifest)

    def decode(self, payload: bytes, version: FormatVersion) -> FakeSection:
        self.calls.append("decode")
        section = decode(payload, FakeSection, self.contract.manifest)
        if section.header.format_version != version:
            raise CanonicalEncodingError("section bytes do not match their format version")
        return section
