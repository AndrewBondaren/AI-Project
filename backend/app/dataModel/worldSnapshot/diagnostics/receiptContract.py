"""Relations between an input section and its handler receipt."""
from typing import Annotated, Self
from pydantic import BeforeValidator, Field, StrictInt, model_validator
from app.dataModel.patch.changes.header import PatchRef
from app.dataModel.patch.registry.sectionMetadata import SectionKey
from app.dataModel.worldSnapshot.metadata.metadataIssues import SnapshotMetadataFieldIssue, SnapshotMetadataRelationIssue, SnapshotReceiptStructuralIssue
from app.dataModel.worldSnapshot.metadata.metadataAdmission import SnapshotDiagnosticRecord, exact_roster


class ReceiptSectionMismatch(SnapshotDiagnosticRecord):
    section_index: Annotated[StrictInt, Field(ge=0)]
    expected_section_key: SectionKey
    actual_section_key: SectionKey

    @model_validator(mode="after")
    def different_keys(self) -> Self:
        if self.expected_section_key == self.actual_section_key:
            raise ValueError("section mismatch requires different keys")
        return self


class ReceiptChangedPatchNotInInput(SnapshotDiagnosticRecord):
    section_index: Annotated[StrictInt, Field(ge=0)]
    section_key: SectionKey
    changed_index: Annotated[StrictInt, Field(ge=0)]
    patch_ref: PatchRef


RECEIPT_CONTRACT_ROSTER = (ReceiptSectionMismatch, ReceiptChangedPatchNotInInput,
                         SnapshotMetadataFieldIssue, SnapshotMetadataRelationIssue, SnapshotReceiptStructuralIssue)


def _admit_contract(value: object) -> object:
    return exact_roster(value, RECEIPT_CONTRACT_ROSTER)


type ReceiptContractIssue = Annotated[ReceiptSectionMismatch | ReceiptChangedPatchNotInInput
    | SnapshotMetadataFieldIssue | SnapshotMetadataRelationIssue | SnapshotReceiptStructuralIssue,
    BeforeValidator(_admit_contract)]
