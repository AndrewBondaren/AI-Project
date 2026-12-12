"""Closed test-only Time, subject A and Lifecycle composition contracts."""
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from app.dataModel.lifecycle.results.applyIssue import LifecycleApplyIssue
from app.dataModel.lifecycle.results.errors import LifecycleSectionRefused
from app.dataModel.patch.request.assembly import PatchSetAssemblyInput
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from app.dataModel.patch.results.sectionResult import SectionRefused
from app.dataModel.time.changes.advance import PrepareAdvance
from app.dataModel.time.changes.section import TimeAdvanceSection
from app.dataModel.time.results.commit import TimeCommitRelationIssue
from app.dataModel.time.results.errors import TimeAdvanceMustBePositive, TimeRangeOverflow
from app.dataModel.time.results.section import TimeSectionContextMismatch
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from tests.lifecycle.support.domainSections import MockSubjectIssue, TestDomainSectionA
from tests.lifecycle.support.mixedContracts import LifecycleSectionAB, PrepareLifecycleSectionAB


TimeLifecycleSection = TimeAdvanceSection | TestDomainSectionA | LifecycleSectionAB
TimeLifecycleDiagnostic = TimeCommitRelationIssue | LifecycleApplyIssue | MockSubjectIssue


class TimeLifecycleAssemblyInput(PatchSetAssemblyInput[TimeLifecycleSection]):
    pass


class TimeLifecyclePatchSet(PatchSet[TimeLifecycleSection]):
    pass


class TimeLifecycleSectionRefused(SectionRefused[TimeLifecycleDiagnostic]):
    pass


class TimeLifecycleSnapshotApplyResult(SnapshotApplyResult[TimeLifecycleDiagnostic]):
    pass


class TimeLifecycleChangesInput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    time_request: PrepareAdvance
    section_request: PrepareLifecycleSectionAB
    subject_section: TestDomainSectionA
    assembly_input: TimeLifecycleAssemblyInput

    @field_validator("assembly_input")
    @classmethod
    def require_empty_sections(cls, value: TimeLifecycleAssemblyInput) -> TimeLifecycleAssemblyInput:
        if value.sections:
            raise ValueError("initial assembly input must have empty sections")
        return value


class TimeLifecyclePrepareOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: TimeLifecycleAssemblyInput | LifecycleSectionRefused | TimeSectionContextMismatch | TimeAdvanceMustBePositive | TimeRangeOverflow


class TimeLifecycleAssembleOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: TimeLifecyclePatchSet | PatchSetAssemblyRefused


class TimeLifecycleWriteOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: TimeLifecycleSnapshotApplyResult | LifecycleSectionRefused | TimeSectionContextMismatch | TimeAdvanceMustBePositive | TimeRangeOverflow | PatchSetAssemblyRefused


class TimeLifecyclePrepareState(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    request: TimeLifecycleChangesInput
    stage: Literal["lifecycle", "time"]
    lifecycle_section: LifecycleSectionAB | None

    @model_validator(mode="after")
    def coherent_stage(self) -> Self:
        if (self.stage == "lifecycle") != (self.lifecycle_section is None):
            raise ValueError("lifecycle stage requires no section; time stage requires a section")
        return self


class TimeLifecycleWriteState(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    request: TimeLifecycleChangesInput
    stage: Literal["prepare", "assemble", "apply"]
