"""Closed metadata relation facts owned by Snapshot."""
from typing import Annotated, Literal, Self, get_args

from pydantic import BeforeValidator, Field, StrictInt, model_validator

from app.dataModel.identity.uid import EntityUid
from app.dataModel.patch.changes.header import PatchRef
from app.dataModel.patch.registry.sectionMetadata import SectionKey
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef, WorldSnapshotRef, PlayerSnapshotRef, SnapshotChainKind
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef
from app.dataModel.worldSnapshot.metadata.metadataCode import SnapshotMetadataCode as Code
from app.dataModel.worldSnapshot.metadata.metadataAdmission import SnapshotDiagnosticRecord, original_models, exact_roster

type MetadataIndex = Annotated[StrictInt, Field(ge=0)]


def _check_snapshot_refs(value: object) -> None:
    """Snapshot owns admission of refs embedded in its relation facts."""
    for record in original_models(value):
        if isinstance(record, WorldSnapshotRef):
            if type(record) is not WorldSnapshotRef or record.kind is not SnapshotChainKind.WORLD:
                raise ValueError("original world snapshot requires exact class and WORLD kind")
        elif isinstance(record, PlayerSnapshotRef):
            if type(record) is not PlayerSnapshotRef or record.kind is not SnapshotChainKind.PLAYER:
                raise ValueError("original player snapshot requires exact class and PLAYER kind")


class _Details(SnapshotDiagnosticRecord):

    @classmethod
    def _check_original(cls, value: object) -> None:
        _check_snapshot_refs(value)
        if isinstance(value, _Details):
            code = getattr(value, "code")
            if type(code) is not Code or code not in get_args(cls.model_fields["code"].annotation):
                raise ValueError("wrong original details code")


class DuplicateExpectationDetails(_Details):
    code: Literal[Code.DUPLICATE_EXPECTATION]
    expected_player_index: MetadataIndex
    player_uid: EntityUid


class UnexpectedPlayerDetails(_Details):
    code: Literal[Code.UNEXPECTED_PLAYER]
    assigned_player_index: MetadataIndex
    player_uid: EntityUid


class MissingPlayerDetails(_Details):
    code: Literal[Code.MISSING_PLAYER]
    expected_player_index: MetadataIndex
    player_uid: EntityUid


class SelfParentDetails(_Details):
    code: Literal[Code.SELF_PARENT]
    snapshot: SnapshotRef


class MissingBaseDetails(_Details):
    code: Literal[Code.MISSING_BASE]
    expected: SnapshotRef


class BaseIdentityDetails(_Details):
    code: Literal[Code.BASE_IDENTITY]
    expected: SnapshotRef
    actual: SnapshotRef

    @model_validator(mode="after")
    def different_refs(self) -> Self:
        if self.expected == self.actual:
            raise ValueError("base identity requires different refs")
        return self


class UnexpectedBaseDetails(_Details):
    code: Literal[Code.UNEXPECTED_BASE]
    actual: SnapshotRef


class DuplicateSectionDetails(_Details):
    code: Literal[Code.DUPLICATE_SECTION]
    section_index: MetadataIndex
    section_key: SectionKey


class ForeignOperationDetails(_Details):
    code: Literal[Code.FOREIGN_OPERATION]
    section_index: MetadataIndex
    changed_index: MetadataIndex
    patch_ref: PatchRef
    expected_operation_id: EntityUid

    @model_validator(mode="after")
    def different_operations(self) -> Self:
        if self.patch_ref.operation_id == self.expected_operation_id:
            raise ValueError("foreign operation requires different operation ids")
        return self


class ForeignHistoryDetails(_Details):
    code: Literal[Code.FOREIGN_HISTORY]
    section_index: MetadataIndex
    history_index: MetadataIndex
    history_ref: SectionHistoryRef


class NoopStateDetails(_Details):
    code: Literal[Code.NOOP_STATE]
    section_index: MetadataIndex
    state_index: MetadataIndex
    state_ref: SectionStateRef


class SupersededStateDetails(_Details):
    code: Literal[Code.SUPERSEDED_STATE]
    section_index: MetadataIndex
    state_index: MetadataIndex
    state_ref: SectionStateRef


class UnreachableStateDetails(_Details):
    code: Literal[Code.UNREACHABLE_STATE]
    section_index: MetadataIndex
    state_index: MetadataIndex
    state_ref: SectionStateRef


class MissingPackDetails(_Details):
    code: Literal[Code.MISSING_PACK]


RELATION_DETAILS_ROSTER = (
    DuplicateExpectationDetails, UnexpectedPlayerDetails, MissingPlayerDetails, SelfParentDetails,
    MissingBaseDetails, BaseIdentityDetails, UnexpectedBaseDetails, DuplicateSectionDetails,
    ForeignOperationDetails, ForeignHistoryDetails, NoopStateDetails, SupersededStateDetails,
    UnreachableStateDetails, MissingPackDetails,
)


def admit_original_details(value: object) -> object:
    """Check original relation facts before a caller normalizes their union."""
    exact_roster(value, RELATION_DETAILS_ROSTER)
    if isinstance(value, _Details):
        type(value)._check_original(value)
    return value


type SnapshotMetadataRelationDetails = Annotated[
    DuplicateExpectationDetails | UnexpectedPlayerDetails | MissingPlayerDetails | SelfParentDetails
    | MissingBaseDetails | BaseIdentityDetails | UnexpectedBaseDetails | DuplicateSectionDetails
    | ForeignOperationDetails | ForeignHistoryDetails | NoopStateDetails | SupersededStateDetails
    | UnreachableStateDetails | MissingPackDetails,
    Field(discriminator="code"), BeforeValidator(admit_original_details),
]
