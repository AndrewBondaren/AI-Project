"""Clock commit operands and assigned targets, without publication claims."""

import unittest

from pydantic import ValidationError

from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.time.changes.advance import TimeAdvanceProposal
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection, TimeAdvancePatch
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.results.commit import TimeCommitFault, TimeCommitFaultCode, TimeCommitIssueCode, TimeCommitRelationIssue
from app.dataModel.time.results.refusal import TimeSectionRefused
from app.dataModel.time.storage.append import TimeStateAppend
from app.dataModel.time.storage.state import CLOCK_SECTION
from app.dataModel.time.values.interval import TimeInterval
from app.dataModel.time.values.point import TimePoint
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.reads.sectionSource import InitialSectionSource
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind


def publication(identity: str = "q", timeline: str = "t", head: WorldSnapshotRef | None = None) -> WorldPublicationRef:
    return WorldPublicationRef(world_uid="w", publication_id=identity, pack_hash="a" * 64,
        snapshot_head=head, active_timeline_id=timeline, gameplay_started=True)


def point(seconds: int = 0, timeline: str = "t") -> TimePoint:
    return TimePoint(world_uid="w", timeline_id=timeline, seconds=seconds, nanoseconds=9)


def proposal() -> TimeAdvanceProposal:
    return TimeAdvanceProposal(operation_id="op", base=TimeCapture(publication=publication(), point=point()),
        interval=TimeInterval(start=point(), end=point(1)))


def request(operation: str = "op", expected: WorldPublicationRef | None = None) -> PrepareTimeAdvanceSection:
    return PrepareTimeAdvanceSection(proposal=proposal(), operation_id=operation,
        expected_world=publication() if expected is None else expected)


class TimeCommitContractTests(unittest.TestCase):
    def test_refusal_preserves_concrete_diagnostics(self):
        issue = TimeCommitRelationIssue(code=TimeCommitIssueCode.STATE_MISMATCH,
            request=request(), observed=point(2))
        refusal = TimeSectionRefused(category=SnapshotApplyOutcomeKind.CONFLICT, diagnostics=(issue,))
        restored = TimeSectionRefused.model_validate_json(refusal.model_dump_json())
        self.assertEqual(restored, refusal)
        self.assertIs(type(restored.diagnostics[0]), TimeCommitRelationIssue)
        for diagnostics in ((), [issue]):
            with self.subTest(diagnostics=diagnostics), self.assertRaises(ValidationError):
                TimeSectionRefused.model_validate({"category": SnapshotApplyOutcomeKind.CONFLICT,
                    "diagnostics": diagnostics})
        with self.assertRaises(ValidationError):
            TimeSectionRefused(category=SnapshotApplyOutcomeKind.COMMITTED, diagnostics=(issue,))

    def test_relation_operands_and_roundtrip(self):
        issues = (
            TimeCommitRelationIssue(code=TimeCommitIssueCode.OPERATION_MISMATCH,
                request=request("other"), observed=None),
            TimeCommitRelationIssue(code=TimeCommitIssueCode.PUBLICATION_MISMATCH,
                request=request(expected=publication("other")), observed=None),
            TimeCommitRelationIssue(code=TimeCommitIssueCode.TIMELINE_MISMATCH,
                request=request(expected=publication("other", "branch")), observed=None),
            TimeCommitRelationIssue(code=TimeCommitIssueCode.STATE_MISMATCH,
                request=request(), observed=point(2)),
        )
        collector = ValidatorAggregationHelper((TimeCommitRelationIssue,))
        for issue in issues:
            with self.subTest(code=issue.code):
                collector.add(issue)
                self.assertEqual(TimeCommitRelationIssue.model_validate_json(issue.model_dump_json()), issue)
                self.assertIs(type(issue.code), TimeCommitIssueCode)
        self.assertEqual(collector.snapshot(), issues)

    def test_equal_operands_cannot_claim_mismatch(self):
        for code in TimeCommitIssueCode:
            with self.subTest(code=code), self.assertRaises(ValidationError):
                TimeCommitRelationIssue(code=code, request=request(),
                    observed=point() if code is TimeCommitIssueCode.STATE_MISMATCH else None)

    def test_state_comparison_requires_exact_query_and_scope(self):
        for context, observed in ((request(), None), (request(), point(2, "foreign")),
                                  (request(expected=publication("different")), point(2))):
            with self.subTest(context=context, observed=observed), self.assertRaises(ValidationError):
                TimeCommitRelationIssue(code=TimeCommitIssueCode.STATE_MISMATCH,
                    request=context, observed=observed)
        with self.assertRaises(ValidationError):
            TimeCommitRelationIssue(code=TimeCommitIssueCode.OPERATION_MISMATCH,
                request=request("other"), observed=point(2))

    def test_append_retains_patch_and_separates_source_from_target(self):
        patch = TimeAdvancePatch(header=PatchHeader(ref=PatchRef(operation_id="op",
            section_key=CLOCK_SECTION, ordinal=0), format_version=1, depends_on=(), artifacts=()),
            proposal=proposal())
        snapshot = WorldSnapshotRef(world_uid="w", timeline_id="t", snapshot_id="new")
        target = publication("next", head=snapshot)
        source = InitialSectionSource(query_publication=publication(), source_publication=publication(),
            section_key=CLOCK_SECTION)
        append = TimeStateAppend(operation_id="op", snapshot=snapshot, patch=patch,
            next_publication=target, source=source)
        self.assertEqual(append.patch, patch)
        self.assertEqual(append.source.query_publication, patch.proposal.base.publication)
        self.assertNotEqual(append.source.query_publication, append.next_publication)
        self.assertEqual(TimeStateAppend.model_validate_json(append.model_dump_json()), append)
        with self.assertRaises(ValidationError):
            TimeStateAppend(operation_id="different", snapshot=snapshot, patch=patch,
                next_publication=target, source=source)
        with self.assertRaises(ValidationError):
            TimeStateAppend(operation_id="op", snapshot=snapshot, patch=patch,
                next_publication=publication(), source=source)

    def test_read_and_append_fault_addresses(self):
        snapshot = WorldSnapshotRef(world_uid="w", timeline_id="t", snapshot_id="new")
        state = SectionStateRef(snapshot=snapshot, section_key=CLOCK_SECTION, format_version=1)
        for code in TimeCommitFaultCode:
            append = code in (TimeCommitFaultCode.TARGET_COLLISION, TimeCommitFaultCode.APPEND_PROVENANCE_MISMATCH)
            fault = TimeCommitFault(code=code, publication=publication(), state_ref=state,
                target=snapshot if append else None)
            self.assertEqual(TimeCommitFault.model_validate_json(fault.model_dump_json()), fault)
            with self.subTest(code=code), self.assertRaises(ValidationError):
                TimeCommitFault(code=code, publication=publication(), state_ref=state,
                    target=None if append else snapshot)


if __name__ == "__main__":
    unittest.main()
