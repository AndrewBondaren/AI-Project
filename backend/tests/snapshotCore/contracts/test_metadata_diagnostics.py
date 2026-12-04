"""Original-record admission through real collectors and both exception carriers."""
import json
import unittest
from enum import StrEnum

from pydantic import TypeAdapter, ValidationError

from app.application.worldSnapshot.errors import SnapshotReceiptContractError
from app.application.worldSnapshot.service.snapshotMetadataBuilder import SnapshotMetadataFailure
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.patch.changes.header import PatchRef
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.worldSnapshot.diagnostics.receiptContract import (
    ReceiptChangedPatchNotInInput, ReceiptSectionMismatch, ReceiptContractIssue, RECEIPT_CONTRACT_ROSTER,
)
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef, PlayerSnapshotRef
from app.dataModel.worldSnapshot.metadata import metadataRelationDetails as D
from app.dataModel.worldSnapshot.metadata.metadataCode import SnapshotMetadataCode as C
from app.dataModel.worldSnapshot.metadata.metadataIssues import (
    SnapshotMetadataRelationIssue as Relation, SnapshotMetadataFieldIssue as FieldIssue,
    SnapshotMetadataArgumentIssue as Argument, SnapshotReceiptStructuralIssue as Structural,
    SnapshotBuilderIssue, BUILDER_ISSUE_ROSTER,
)
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef


class MetadataDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.world = WorldSnapshotRef(world_uid="w", timeline_id="t", snapshot_id="s")
        self.player = PlayerSnapshotRef(player_uid="p", snapshot_id="p-s")
        self.patch = PatchRef(operation_id="foreign", section_key="test", ordinal=0)
        self.history = SectionHistoryRef(snapshot=self.world, section_key="test", format_version=1)
        self.state = SectionStateRef(snapshot=self.player, section_key="test", format_version=1)
        self.details = (
            D.DuplicateExpectationDetails(code=C.DUPLICATE_EXPECTATION, expected_player_index=2, player_uid="p"),
            D.UnexpectedPlayerDetails(code=C.UNEXPECTED_PLAYER, assigned_player_index=2, player_uid="p"),
            D.MissingPlayerDetails(code=C.MISSING_PLAYER, expected_player_index=2, player_uid="p"),
            D.SelfParentDetails(code=C.SELF_PARENT, snapshot=self.world),
            D.MissingBaseDetails(code=C.MISSING_BASE, expected=self.player),
            D.BaseIdentityDetails(code=C.BASE_IDENTITY, expected=self.world, actual=self.player),
            D.UnexpectedBaseDetails(code=C.UNEXPECTED_BASE, actual=self.world),
            D.DuplicateSectionDetails(code=C.DUPLICATE_SECTION, section_index=3, section_key="test"),
            D.ForeignOperationDetails(code=C.FOREIGN_OPERATION, section_index=3, changed_index=2,
                                      patch_ref=self.patch, expected_operation_id="op"),
            D.ForeignHistoryDetails(code=C.FOREIGN_HISTORY, section_index=3, history_index=2, history_ref=self.history),
            D.NoopStateDetails(code=C.NOOP_STATE, section_index=3, state_index=2, state_ref=self.state),
            D.SupersededStateDetails(code=C.SUPERSEDED_STATE, section_index=3, state_index=2, state_ref=self.state),
            D.UnreachableStateDetails(code=C.UNREACHABLE_STATE, section_index=3, state_index=2, state_ref=self.state),
            D.MissingPackDetails(code=C.MISSING_PACK),
        )
        path = CheckedPath.from_pydantic_loc(SectionApplyReceipt, ("changed", 0, "ordinal"))
        self.field = FieldIssue(code=C.INVALID_RECEIPT, path=path, section_index=3, message="bad")
        self.structural = Structural(code=C.INVALID_RECEIPT, section_index=3, loc=(), message="bad")
        self.argument = Argument(code=C.INVALID_TURN_ID, message="bad")

    def assert_transfer(self, issue):
        rosters = []
        if type(issue) in BUILDER_ISSUE_ROSTER:
            rosters.append((BUILDER_ISSUE_ROSTER, SnapshotMetadataFailure))
        if type(issue) in RECEIPT_CONTRACT_ROSTER:
            rosters.append((RECEIPT_CONTRACT_ROSTER, SnapshotReceiptContractError))
        for roster, carrier in rosters:
            collector = ValidatorAggregationHelper(roster)
            collector.add(issue)
            self.assertIs(collector.snapshot()[0], issue)
            failure = carrier((issue,))
            self.assertIs(failure.diagnostics[0], issue)
            self.assertEqual(failure.args, ((issue,),))

    def assert_rejected(self, issue):
        for roster, carrier in ((BUILDER_ISSUE_ROSTER, SnapshotMetadataFailure),
                                (RECEIPT_CONTRACT_ROSTER, SnapshotReceiptContractError)):
            with self.assertRaises(ValueError):
                ValidatorAggregationHelper(roster).add(issue)
            with self.assertRaises(ValueError):
                carrier((issue,))

    def test_all_fourteen_variants_python_dict_json_and_transfer(self):
        self.assertEqual({type(d) for d in self.details}, set(D.RELATION_DETAILS_ROSTER))
        for detail in self.details:
            with self.subTest(detail=type(detail).__name__):
                issue = Relation(details=detail, message="bad")
                self.assert_transfer(issue)
                for restored in (Relation.model_validate(issue), Relation.model_validate(issue.model_dump()),
                                 Relation.model_validate_json(issue.model_dump_json())):
                    self.assertIs(type(restored.details), type(detail))
                    self.assertIs(type(restored.code), C)
                    self.assertEqual(restored, issue)
                self.assertEqual(set(json.loads(issue.model_dump_json())), {"details", "message"})
                for field in type(detail).model_fields:
                    for mutation in ("missing", "null"):
                        data = detail.model_dump(mode="json")
                        if mutation == "missing":
                            del data[field]
                        else:
                            data[field] = None
                        with self.assertRaises(ValidationError):
                            TypeAdapter(D.SnapshotMetadataRelationDetails).validate_json(json.dumps(data))
                for value in (True, -1):
                    for field in type(detail).model_fields:
                        if field.endswith("_index"):
                            with self.assertRaises(ValidationError):
                                type(detail).model_validate({**detail.model_dump(), field: value})

    def test_original_codes_all_variants_and_structural_records(self):
        for record in (*self.details, self.field, self.structural, self.argument):
            foreign = StrEnum("Foreign", {"CODE": record.code.value})
            for bad in (record.code.value, foreign.CODE, C.INVALID_ARTIFACT):
                forged = record.model_copy(update={"code": bad})
                with self.subTest(record=type(record).__name__, bad=repr(bad)):
                    with self.assertRaises(ValueError):
                        type(record).model_validate(forged, strict=True)
                    if type(record) in D.RELATION_DETAILS_ROSTER:
                        with self.assertRaises(ValueError):
                            TypeAdapter(D.SnapshotMetadataRelationDetails).validate_python(forged)
                        with self.assertRaises(ValueError):
                            Relation.model_validate({"details": forged, "message": "bad"})
                        forged = Relation.model_construct(details=forged, message="bad")
                    self.assert_rejected(forged)

    def test_recursive_refs_direct_history_state_world_player(self):
        for ref in (self.world, self.player):
            foreign = StrEnum("ForeignKind", {"KIND": ref.kind.value})
            subclass = type("ForeignRef", (type(ref),), {})
            missing = ref.model_copy()
            del missing.__dict__["kind"]
            refs = (ref.model_copy(update={"kind": ref.kind.value}),
                    ref.model_copy(update={"kind": foreign.KIND}), missing,
                    ref.model_copy(update={"extra": 1}), subclass(**ref.model_dump()))
            for bad in refs:
                history = self.history.model_copy(update={"snapshot": bad})
                state = self.state.model_copy(update={"snapshot": bad})
                details = (D.SelfParentDetails.model_construct(code=C.SELF_PARENT, snapshot=bad),
                           D.ForeignHistoryDetails.model_construct(code=C.FOREIGN_HISTORY, section_index=0,
                                                                  history_index=0, history_ref=history),
                           D.NoopStateDetails.model_construct(code=C.NOOP_STATE, section_index=0,
                                                             state_index=0, state_ref=state))
                for detail in details:
                    self.assert_rejected(Relation.model_construct(details=detail, message="bad"))
                    with self.assertRaises(ValueError):
                        Relation.model_validate({"details": dict(vars(detail)), "message": "bad"})
            for detail in (D.SelfParentDetails(code=C.SELF_PARENT, snapshot=ref),
                           D.ForeignHistoryDetails(code=C.FOREIGN_HISTORY, section_index=0, history_index=0,
                               history_ref=self.history.model_copy(update={"snapshot": ref})),
                           D.NoopStateDetails(code=C.NOOP_STATE, section_index=0, state_index=0,
                               state_ref=self.state.model_copy(update={"snapshot": ref}))):
                self.assert_transfer(Relation(details=detail, message="bad"))

    def test_patch_and_field_path_recursive_admission(self):
        bad_patch = self.patch.model_copy(update={"ordinal": True})
        detail = self.details[8].model_copy(update={"patch_ref": bad_patch})
        self.assert_rejected(Relation.model_construct(details=detail, message="bad"))
        self.assert_rejected(ReceiptChangedPatchNotInInput.model_construct(
            section_index=0, changed_index=0, section_key=self.patch.section_key, patch_ref=bad_patch))
        paths = [self.field.path.model_copy(update={"segments": list(self.field.path.segments)})]
        for record, field in ((self.field.path.root, "qualname"), (self.field.path.segments[0], "kind")):
            missing = record.model_copy()
            del missing.__dict__[field]
            paths.append(self.field.path.model_copy(update={
                "root": missing} if field == "qualname" else {"segments": (missing, *self.field.path.segments[1:])}))
        for path in paths:
            self.assert_rejected(self.field.model_copy(update={"path": path}))
            with self.assertRaises(ValueError):
                FieldIssue.model_validate({**vars(self.field), "path": path})
        for issue in (self.field, self.structural, self.argument,
                      ReceiptSectionMismatch(section_index=0, expected_section_key="a", actual_section_key="b"),
                      ReceiptChangedPatchNotInInput(section_index=0, changed_index=0,
                                                   section_key=self.patch.section_key, patch_ref=self.patch)):
            self.assert_transfer(issue)
            self.assertEqual(type(issue).model_validate_json(issue.model_dump_json()), issue)

    def test_exact_rosters_completeness_legacy_and_carrier_shape(self):
        issue = Relation(details=self.details[-1], message="bad")
        for record in (issue, self.field, self.structural, self.argument):
            subclass = type("ForeignIssue", (type(record),), {})
            self.assert_rejected(subclass(**record.model_dump()))
            for field in type(record).model_fields:
                missing = record.model_copy()
                del missing.__dict__[field]
                self.assert_rejected(missing)
            self.assert_rejected(record.model_copy(update={"extra": 1}))
        for detail in self.details:
            for field in type(detail).model_fields:
                missing = detail.model_copy()
                del missing.__dict__[field]
                self.assert_rejected(Relation.model_construct(details=missing, message="bad"))
            self.assert_rejected(Relation.model_construct(
                details=detail.model_copy(update={"extra": 1}), message="bad"))
            with self.assertRaises(ValueError):
                type(detail).model_validate({**detail.model_dump(), "extra": 1})
            subclass = type("ForeignDetails", (type(detail),), {})
            with self.assertRaises(ValueError):
                Relation(details=subclass(**detail.model_dump()), message="bad")
            for extra in ("retained", "address", "location", "snapshot", "destination", "code"):
                with self.assertRaises(ValueError):
                    Relation.model_validate_json(json.dumps({**json.loads(Relation(details=detail, message="bad").model_dump_json()), extra: None}))
        for code in ("unknown", C.FOREIGN_DESTINATION.value, C.INVALID_RETENTION.value, C.INVALID_ARTIFACT.value,
                     C.DUPLICATE_ARTIFACT.value, C.UNASSIGNED_ARTIFACT.value, C.MISSING_PERSISTED_BASE.value):
            with self.assertRaises(ValueError):
                Relation.model_validate_json(json.dumps({"details": {"code": code}, "message": "bad"}))
        for carrier in (SnapshotMetadataFailure, SnapshotReceiptContractError):
            for payload in ((), [], [issue], ({"details": {}},), (object(),)):
                with self.assertRaises(ValueError):
                    carrier(payload)
        for union in (SnapshotBuilderIssue, ReceiptContractIssue):
            subclass = type("ForeignRelation", (Relation,), {})
            with self.assertRaises(ValueError):
                TypeAdapter(union).validate_python(subclass(details=self.details[-1], message="bad"))

    def test_field_structural_wire_shape_root_and_python_lists(self):
        for issue in (self.field, self.structural, self.argument):
            for field in type(issue).model_fields:
                for mutation in ("missing", "null"):
                    data = json.loads(issue.model_dump_json())
                    if mutation == "missing":
                        del data[field]
                    else:
                        data[field] = None
                    with self.assertRaises(ValueError):
                        type(issue).model_validate_json(json.dumps(data))
            for extra in ("location", "destination", "retained", "diagnostic_path"):
                with self.assertRaises(ValueError):
                    type(issue).model_validate_json(json.dumps({**json.loads(issue.model_dump_json()), extra: None}))
        with self.assertRaises(ValueError):
            Structural.model_validate({**vars(self.structural), "loc": ["changed"]})
        path = self.field.path.model_dump()
        path["segments"] = list(path["segments"])
        with self.assertRaises(ValueError):
            FieldIssue.model_validate({**vars(self.field), "path": path})
        with self.assertRaises(ValueError):
            Structural(code=C.INVALID_RECEIPT, section_index=0, loc=(True,), message="bad")
        negative_loc = Structural(code=C.INVALID_RECEIPT, section_index=0, loc=(-2,), message="bad")
        self.assert_transfer(negative_loc)
        wrong_path = CheckedPath.from_pydantic_loc(PatchRef, ("ordinal",))
        with self.assertRaises(ValueError):
            FieldIssue(code=C.INVALID_RECEIPT, section_index=0, path=wrong_path, message="bad")
        for union in (SnapshotBuilderIssue, ReceiptContractIssue):
            for issue in (self.field, self.structural):
                self.assertEqual(TypeAdapter(union).validate_json(issue.model_dump_json()), issue)

    def test_nested_patch_and_path_subclasses_and_missing_fields(self):
        for source in (self.patch, self.field.path, self.field.path.root, self.field.path.segments[0]):
            subclass = type("ForeignNested", (type(source),), {})
            mutations = [subclass(**source.model_dump()), source.model_copy(update={"extra": 1})]
            for field in type(source).model_fields:
                missing = source.model_copy()
                del missing.__dict__[field]
                mutations.append(missing)
            for bad in mutations:
                if source is self.patch:
                    self.assert_rejected(Relation.model_construct(
                        details=self.details[8].model_copy(update={"patch_ref": bad}), message="bad"))
                    self.assert_rejected(ReceiptChangedPatchNotInInput.model_construct(
                        section_index=0, changed_index=0, section_key=self.patch.section_key, patch_ref=bad))
                    with self.assertRaises(ValueError):
                        ReceiptChangedPatchNotInInput.model_validate(dict(section_index=0, changed_index=0,
                            section_key=self.patch.section_key, patch_ref=bad))
                else:
                    path = bad if source is self.field.path else self.field.path.model_copy(update=(
                        {"root": bad} if source is self.field.path.root else
                        {"segments": (bad, *self.field.path.segments[1:])}))
                    self.assert_rejected(self.field.model_copy(update={"path": path}))

    def test_local_relations_and_ordered_carrier_args(self):
        with self.assertRaises(ValueError):
            D.BaseIdentityDetails(code=C.BASE_IDENTITY, expected=self.world, actual=self.world)
        with self.assertRaises(ValueError):
            D.ForeignOperationDetails(code=C.FOREIGN_OPERATION, section_index=0, changed_index=0,
                                      patch_ref=self.patch, expected_operation_id=self.patch.operation_id)
        issues = (self.field, Relation(details=self.details[-1], message="bad"), self.structural)
        for carrier in (SnapshotMetadataFailure, SnapshotReceiptContractError):
            failure = carrier(issues)
            self.assertEqual(failure.args, (issues,))
            for original, stored in zip(issues, failure.diagnostics, strict=True):
                self.assertIs(original, stored)
        with self.assertRaises(ValueError):
            SnapshotReceiptContractError((self.argument,))


if __name__ == "__main__":
    unittest.main()
