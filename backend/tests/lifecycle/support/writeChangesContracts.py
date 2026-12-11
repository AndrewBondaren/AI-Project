"""Closed mock-only envelopes for the common write CALL chain."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from app.dataModel.lifecycle.results.errors import LifecycleSectionRefused
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from tests.lifecycle.support.domainSections import TestDomainSectionA
from tests.lifecycle.support.mixedContracts import PrepareLifecycleSectionAB
from tests.lifecycle.support.snapshotContracts import MockAssemblyInput, MockSnapshotApplyResult


class MockPrepareChangesInput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    section_request: PrepareLifecycleSectionAB
    subject_section: TestDomainSectionA
    assembly_input: MockAssemblyInput

    @field_validator("assembly_input")
    @classmethod
    def require_empty_sections(cls, value: MockAssemblyInput) -> MockAssemblyInput:
        if value.sections:
            raise ValueError("initial assembly input must have empty sections")
        return value


class MockPrepareChangesOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: MockAssemblyInput | LifecycleSectionRefused


class MockWriteChangesInput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    preparation: MockPrepareChangesInput


class MockWriteChangesOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: MockSnapshotApplyResult | LifecycleSectionRefused | PatchSetAssemblyRefused


class MockWriteChangesState(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    stage: Literal["prepare", "assemble", "apply"]
    request: MockWriteChangesInput
