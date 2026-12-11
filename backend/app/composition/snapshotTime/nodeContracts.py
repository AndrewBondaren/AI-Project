"""Closed Time write transport; domain models retain their owning semantics."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, field_validator

from app.composition.snapshotTime.contracts import TimePatchSet, TimePatchSetAssemblyInput, TimeSnapshotApplyResult
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from app.dataModel.time.changes.advance import PrepareAdvance
from app.dataModel.time.results.errors import TimeAdvanceMustBePositive, TimeRangeOverflow
from app.dataModel.time.results.section import TimeSectionContextMismatch


class TimeWriteChangesInput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    request: PrepareAdvance
    assembly_input: TimePatchSetAssemblyInput

    @field_validator("assembly_input")
    @classmethod
    def require_initial_empty_sections(cls, value: TimePatchSetAssemblyInput) -> TimePatchSetAssemblyInput:
        if value.sections:
            raise ValueError("initial Time assembly input must have empty sections")
        return value


class TimeAssemblePatchSetOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: TimePatchSet | PatchSetAssemblyRefused


class TimeWriteChangesOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    value: TimeSnapshotApplyResult | PatchSetAssemblyRefused | TimeSectionContextMismatch | TimeAdvanceMustBePositive | TimeRangeOverflow


class TimeWriteChangesState(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    stage: Literal["prepare", "assemble", "apply"]
    request: TimeWriteChangesInput
