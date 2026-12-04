"""Build immutable tick metadata from pinned envelopes and assigned participants."""
from collections.abc import Mapping
from typing import Annotated

from pydantic import Field, StrictInt, TypeAdapter, ValidationError

from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.worldSnapshot.metadata.metadataIssues import (
    SnapshotBuilderIssue, SnapshotMetadataCode as Code, SnapshotMetadataArgumentIssue, SnapshotMetadataRelationIssue,
    BUILDER_ISSUE_ROSTER,
)
from app.dataModel.worldSnapshot.metadata import metadataRelationDetails as D

from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
from app.application.worldSnapshot.validation.receiptProvenance import (
    validate_receipt_provenance, collect_pinned_base_issues, collect_receipt_provenance, patch_matches_operation,
)
from app.application.worldSnapshot.validation.receiptFacts import ReceiptFactsAdmission
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef, WorldSnapshotRef
from app.dataModel.worldSnapshot.metadata.envelope import (
    CreatedAtUtc, PlayerSnapshotMetadata, SnapshotEnvelope, WorldSnapshotMetadata,
)

_TURN = TypeAdapter(Annotated[StrictInt, Field(ge=1)])
_CREATED = TypeAdapter(CreatedAtUtc)


class SnapshotMetadataFailure(ValueError):
    def __init__(self, diagnostics: tuple[SnapshotBuilderIssue, ...]) -> None:
        if type(diagnostics) is not tuple or not diagnostics:
            raise ValueError("diagnostics must be a nonempty tuple of concrete issues")
        errors: ValidatorAggregationHelper[SnapshotBuilderIssue] = ValidatorAggregationHelper(BUILDER_ISSUE_ROSTER)
        for issue in diagnostics:
            errors.add(issue)
        self.diagnostics = errors.snapshot()
        super().__init__(self.diagnostics)


class SnapshotMetadataBuilder:
    @staticmethod
    def build(context: SnapshotApplyContext, turn_id: int, created_at: CreatedAtUtc,
              receipts: tuple[SectionApplyReceipt, ...], bases: Mapping[SnapshotRef, SnapshotEnvelope]) -> tuple[SnapshotEnvelope, ...]:
        """Inherit exact closures and replace only the assigned owner/section."""
        errors: ValidatorAggregationHelper[SnapshotBuilderIssue] = ValidatorAggregationHelper(
            BUILDER_ISSUE_ROSTER)

        try:
            _TURN.validate_python(turn_id, strict=True)
        except ValidationError as error:
            for issue in error.errors():
                errors.add(SnapshotMetadataArgumentIssue(code=Code.INVALID_TURN_ID, message=issue["msg"]))
        try:
            _CREATED.validate_python(created_at, strict=True)
        except ValidationError as error:
            for issue in error.errors():
                errors.add(SnapshotMetadataArgumentIssue(code=Code.INVALID_CREATED_AT, message=issue["msg"]))
        expected = context.validation.expected_world
        players = {}
        for i, head in enumerate(context.validation.expected_players):
            uid = head.player_uid
            if uid in players:
                errors.add(SnapshotMetadataRelationIssue(details=D.DuplicateExpectationDetails(
                    code=Code.DUPLICATE_EXPECTATION, expected_player_index=i, player_uid=uid), message="duplicate expected player"))
            players[uid] = head.expected_head
        parents: dict[SnapshotRef, SnapshotRef | None] = {}
        parents[context.world_snapshot] = expected.snapshot_head
        assigned_uids = set()
        for i, player in enumerate(context.player_snapshots):
            uid = player.player_uid
            if uid not in players or uid in assigned_uids:
                errors.add(SnapshotMetadataRelationIssue(details=D.UnexpectedPlayerDetails(
                    code=Code.UNEXPECTED_PLAYER, assigned_player_index=i, player_uid=uid), message="unmatched or duplicate assigned player"))
            assigned_uids.add(uid)
            parents[player] = players.get(uid)
        for i, head in enumerate(context.validation.expected_players):
            uid = head.player_uid
            if uid not in assigned_uids:
                errors.add(SnapshotMetadataRelationIssue(details=D.MissingPlayerDetails(
                    code=Code.MISSING_PLAYER, expected_player_index=i, player_uid=uid), message="missing assigned player"))
        for ref, parent in parents.items():
            if ref == parent:
                errors.add(SnapshotMetadataRelationIssue(details=D.SelfParentDetails(
                    code=Code.SELF_PARENT, snapshot=ref), message="assigned snapshot cannot be its own parent"))
        for issue in collect_pinned_base_issues(context.validation, bases):
            errors.add(issue)
        if not isinstance(receipts, tuple):
            errors.add(SnapshotMetadataArgumentIssue(code=Code.INVALID_RECEIPTS, message="receipts must be a tuple"))
        validated: list[SectionApplyReceipt] = []
        seen_sections = set()
        for i, raw in enumerate(receipts if isinstance(receipts, tuple) else ()):
            facts = ReceiptFactsAdmission.admit(raw, section_index=i)
            for issue in facts.structural_issues:
                errors.add(issue)
            if facts.validated is not None:
                validated.append(facts.validated)
            if facts.section_key is not None:
                if facts.section_key in seen_sections:
                    errors.add(SnapshotMetadataRelationIssue(details=D.DuplicateSectionDetails(
                        code=Code.DUPLICATE_SECTION, section_index=i, section_key=facts.section_key), message="duplicate section receipt"))
                seen_sections.add(facts.section_key)
            for item in facts.changed:
                if not patch_matches_operation(item.ref, context.validation.operation_id):
                    errors.add(SnapshotMetadataRelationIssue(details=D.ForeignOperationDetails(
                        code=Code.FOREIGN_OPERATION, section_index=i, changed_index=item.index, patch_ref=item.ref,
                        expected_operation_id=context.validation.operation_id), message="patch belongs to another operation"))
            for issue in collect_receipt_provenance(facts, context, bases):
                errors.add(issue)
        pack = context.next_publication.pack_hash
        if pack is None:
            errors.add(SnapshotMetadataRelationIssue(details=D.MissingPackDetails(code=Code.MISSING_PACK),
                message="runtime metadata requires a pack"))
        errors.raise_if_any(SnapshotMetadataFailure)
        receipts = tuple(validated)
        assert pack is not None
        envelopes: list[SnapshotEnvelope] = []
        for ref, parent in parents.items():
            base = bases[parent] if parent is not None else None
            state = {entry.state.section_key: entry for entry in base.states} if base else {}
            state.update((entry.state.section_key, entry) for receipt in receipts for entry in receipt.states
                         if entry.state.snapshot == ref)
            history = tuple(entry for receipt in receipts for entry in receipt.history if entry.history.snapshot == ref)
            if isinstance(ref, WorldSnapshotRef):
                metadata: SnapshotEnvelope = WorldSnapshotMetadata(ref=ref, parent=expected.snapshot_head,
                    operation_id=context.validation.operation_id, turn_id=turn_id, created_at=created_at,
                    envelope_format_version=1, base_pack_hash=pack,
                    states=tuple(state.values()), history=history)
            else:
                metadata = PlayerSnapshotMetadata(ref=ref, parent=players[ref.player_uid],
                    operation_id=context.validation.operation_id, turn_id=turn_id, created_at=created_at,
                    envelope_format_version=1, states=tuple(state.values()), history=history)
            validate_receipt_provenance(metadata, receipts, base, context.validation.operation_id)
            envelopes.append(metadata)
        return tuple(envelopes)
