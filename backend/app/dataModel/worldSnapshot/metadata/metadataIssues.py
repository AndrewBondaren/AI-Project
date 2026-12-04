"""Snapshot metadata diagnostics produced before envelope construction."""
from typing import Annotated, Literal, Self, assert_never, get_args

from pydantic import BaseModel, BeforeValidator, StrictInt, StrictStr, ValidationInfo, field_validator, model_validator

from app.dataModel.validation.diagnostics.fieldPathError import FieldPathError
from app.dataModel.fields.validatedFieldPath import ModelIdentity
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.dataModel.worldSnapshot.metadata.metadataCode import SnapshotMetadataCode
from app.dataModel.worldSnapshot.metadata.metadataAdmission import SnapshotDiagnosticRecord, exact_roster
from app.dataModel.worldSnapshot.metadata import metadataRelationDetails as D


class SnapshotMetadataFieldIssue(FieldPathError[SnapshotMetadataCode], SnapshotDiagnosticRecord):
    section_index: D.MetadataIndex

    @classmethod
    def _check_original(cls, value: object) -> None:
        super()._check_original(value)
        if isinstance(value, SnapshotMetadataFieldIssue) and value.code is not SnapshotMetadataCode.INVALID_RECEIPT:
            raise ValueError("original field issue requires INVALID_RECEIPT")

    @field_validator("path", mode="before")
    @classmethod
    def json_path_arrays(cls, value: object, info: ValidationInfo) -> object:
        # A model wrap exposes JSON arrays as lists to strict nested tuple schemas.
        if info.mode == "json" and isinstance(value, dict) and isinstance(value.get("segments"), list):
            return {**value, "segments": tuple(value["segments"])}
        return value

    @model_validator(mode="after")
    def owning_path(self) -> Self:
        if self.code is not SnapshotMetadataCode.INVALID_RECEIPT:
            raise ValueError("field issue requires INVALID_RECEIPT")
        if self.path.root != ModelIdentity.of(SectionApplyReceipt):
            raise ValueError("field issue requires SectionApplyReceipt root")
        return self

    @property
    def diagnostic_path(self) -> tuple[str | int, ...]:
        return ("receipts", self.section_index, *self.path.projection())


class SnapshotMetadataArgumentIssue(SnapshotDiagnosticRecord):
    code: Literal[SnapshotMetadataCode.INVALID_TURN_ID, SnapshotMetadataCode.INVALID_CREATED_AT,
                  SnapshotMetadataCode.INVALID_RECEIPTS]
    message: StrictStr

    @classmethod
    def _check_original(cls, value: object) -> None:
        super()._check_original(value)
        if isinstance(value, SnapshotMetadataArgumentIssue):
            if type(value.code) is not SnapshotMetadataCode or value.code not in get_args(cls.model_fields["code"].annotation):
                raise ValueError("wrong original argument code")

    @property
    def diagnostic_path(self) -> tuple[str | int, ...]:
        return ({SnapshotMetadataCode.INVALID_TURN_ID: "turn_id",
                 SnapshotMetadataCode.INVALID_CREATED_AT: "created_at",
                 SnapshotMetadataCode.INVALID_RECEIPTS: "receipts"}[self.code],)


class SnapshotReceiptStructuralIssue(SnapshotDiagnosticRecord):
    code: Literal[SnapshotMetadataCode.INVALID_RECEIPT]
    section_index: D.MetadataIndex
    loc: tuple[StrictStr | StrictInt, ...]
    message: StrictStr

    @classmethod
    def _check_original(cls, value: object) -> None:
        super()._check_original(value)
        if isinstance(value, SnapshotReceiptStructuralIssue) and value.code is not SnapshotMetadataCode.INVALID_RECEIPT:
            raise ValueError("original structural issue requires INVALID_RECEIPT")

    @field_validator("loc", mode="before")
    @classmethod
    def json_loc_array(cls, value: object, info: ValidationInfo) -> object:
        return tuple(value) if info.mode == "json" and isinstance(value, list) else value

    @property
    def diagnostic_path(self) -> tuple[str | int, ...]:
        return ("receipts", self.section_index, *self.loc)


class SnapshotMetadataRelationIssue(SnapshotDiagnosticRecord):
    details: D.SnapshotMetadataRelationDetails
    message: StrictStr

    @classmethod
    def _check_original(cls, value: object) -> None:
        super()._check_original(value)
        details = value.details if isinstance(value, SnapshotMetadataRelationIssue) else (
            value.get("details") if isinstance(value, dict) else None)
        if isinstance(details, BaseModel):
            D.admit_original_details(details)

    @property
    def code(self) -> SnapshotMetadataCode:
        return self.details.code

    @property
    def diagnostic_path(self) -> tuple[str | int, ...]:
        d = self.details
        if isinstance(d, (D.DuplicateExpectationDetails, D.MissingPlayerDetails)):
            return ("validation", "expected_players", d.expected_player_index, "player_uid")
        if isinstance(d, D.UnexpectedPlayerDetails):
            return ("player_snapshots", d.assigned_player_index, "player_uid")
        if isinstance(d, D.SelfParentDetails):
            return ("parents", d.snapshot.snapshot_id)
        if isinstance(d, D.MissingBaseDetails):
            return ("bases", d.expected.snapshot_id)
        if isinstance(d, D.UnexpectedBaseDetails):
            return ("bases", d.actual.snapshot_id)
        if isinstance(d, D.BaseIdentityDetails):
            return ("bases", d.expected.snapshot_id, "ref")
        if isinstance(d, D.DuplicateSectionDetails):
            return ("receipts", d.section_index, "section_key")
        if isinstance(d, D.ForeignOperationDetails):
            return ("receipts", d.section_index, "changed", d.changed_index, "operation_id")
        if isinstance(d, D.ForeignHistoryDetails):
            return ("receipts", d.section_index, "history", d.history_index, "history", "snapshot")
        if isinstance(d, (D.NoopStateDetails, D.UnreachableStateDetails)):
            return ("receipts", d.section_index, "states", d.state_index, "state", "snapshot")
        if isinstance(d, D.SupersededStateDetails):
            return ("receipts", d.section_index, "states", d.state_index)
        if isinstance(d, D.MissingPackDetails):
            return ("context", "next_publication", "pack_hash")
        assert_never(d)


RECEIPT_ADMISSION_ROSTER = (SnapshotMetadataFieldIssue, SnapshotReceiptStructuralIssue)
BUILDER_ISSUE_ROSTER = (*RECEIPT_ADMISSION_ROSTER, SnapshotMetadataRelationIssue, SnapshotMetadataArgumentIssue)
PROVENANCE_ISSUE_ROSTER = (SnapshotMetadataRelationIssue,)


def _admit_receipt(value: object) -> object:
    return exact_roster(value, RECEIPT_ADMISSION_ROSTER)


def _admit_builder(value: object) -> object:
    return exact_roster(value, BUILDER_ISSUE_ROSTER)


type SnapshotReceiptAdmissionIssue = Annotated[
    SnapshotMetadataFieldIssue | SnapshotReceiptStructuralIssue, BeforeValidator(_admit_receipt)]
type SnapshotBuilderIssue = Annotated[
    SnapshotMetadataFieldIssue | SnapshotReceiptStructuralIssue | SnapshotMetadataRelationIssue
    | SnapshotMetadataArgumentIssue, BeforeValidator(_admit_builder)]
