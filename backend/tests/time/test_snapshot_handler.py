"""Handler validation with real borrowed reads; no committed result is simulated."""

import unittest
from dataclasses import replace

from app.application.patch.contracts.sectionHandler import SectionContract
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.time.encoding.manifest import TIME_SECTION_SCHEMA
from app.application.time.encoding.sectionCodec import TimeSectionCodec
from app.application.time.integration.errors import TimeRefusalContractError
from app.application.time.integration.refusalValidator import TimeRefusalValidator
from app.application.time.integration.snapshotHandler import TimeSectionHandler
from app.application.time.storage.acceptedStateReader import TimeAcceptedStateReader
from app.application.time.storage.statePort import IBoundTimeStateWriter
from app.application.worldSnapshot.contracts.commitScope import CommitScope
from app.application.worldSnapshot.service.attemptContextBuilder import SnapshotAttemptContextBuilder
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.results.sectionResult import SectionAccepted
from app.dataModel.patch.sections.section import SectionHeader
from app.dataModel.time.changes.advance import TimeAdvanceProposal
from app.dataModel.time.changes.section import TimeAdvancePatch, TimeAdvanceSection
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.results.commit import TimeCommitIssueCode as Code, TimeCommitRelationIssue
from app.dataModel.time.results.refusal import TimeRefusalContractCode, TimeSectionRefused
from app.dataModel.time.storage.state import CLOCK_SECTION, PublicationTimeState, TimeClockState
from app.dataModel.time.values.interval import TimeInterval
from app.dataModel.time.values.point import TimePoint
from app.dataModel.worldSnapshot.reads.sectionSource import InitialSectionSource
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.db.models.timeStates import TimePublicationRow
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.timeStateReader import SqliteTimeStateReader
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.time.test_commit_contracts import request, point


class ForbiddenWrite:
    def bind(self, scope: CommitScope) -> IBoundTimeStateWriter:
        raise AssertionError("validation must never bind a writer")


class TimeHandlerTests(unittest.TestCase):
    def test_all_refusal_contract_violations_aggregate(self):
        operands = request("different")
        state = TimeCommitRelationIssue(code=Code.STATE_MISMATCH, request=operands, observed=point(2))
        operation = TimeCommitRelationIssue(code=Code.OPERATION_MISMATCH, request=operands, observed=None)
        refusal = TimeSectionRefused(category=Outcome.CONFLICT, diagnostics=(state, operation, operation))
        with self.assertRaises(TimeRefusalContractError) as caught:
            TimeRefusalValidator().validate(refusal, request())
        self.assertEqual(caught.exception.violations, tuple(TimeRefusalContractCode))
        self.assertEqual(caught.exception.refusal, refusal)

    def test_registered_handler_reads_actual_state_and_never_writes_in_validate(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                access = ScopedSqliteAccess(bundle[1].registry)
                contract = SectionContract(key=CLOCK_SECTION, section_model=TimeAdvanceSection,
                    supported_versions=frozenset({1}), manifest=TIME_SECTION_SCHEMA)
                handler = TimeSectionHandler(contract, TimeAcceptedStateReader(SqliteTimeStateReader(access)),
                    ForbiddenWrite(), TimeRefusalValidator())
                registry = SectionRegistry(TimeSectionRefused)
                registry.register(contract, handler, TimeSectionCodec(contract))
                builder = SnapshotAttemptContextBuilder(registry=registry, source_required_keys=(CLOCK_SECTION,))
                base = TimePoint(world_uid="w1", timeline_id="t1", seconds=0, nanoseconds=5)
                end = TimePoint(world_uid="w1", timeline_id="t1", seconds=1, nanoseconds=5)
                proposal = TimeAdvanceProposal(operation_id="op", base=TimeCapture(publication=initial, point=base),
                    interval=TimeInterval(start=base, end=end))
                patch = TimeAdvancePatch(header=PatchHeader(ref=PatchRef(operation_id="op", section_key=CLOCK_SECTION,
                    ordinal=0), format_version=1, depends_on=(), artifacts=()), proposal=proposal)
                section = TimeAdvanceSection(header=SectionHeader(key=CLOCK_SECTION, format_version=1, depends_on=()),
                    patches=(patch,))
                batch = PatchSet[TimeAdvanceSection](format_version=1, operation_id="op", preparation_fingerprint="a" * 64,
                    world_uid="w1", timeline_id="t1", turn_id=1, expected_world=initial, expected_players=(), sections=(section,))
                source = InitialSectionSource(query_publication=initial, source_publication=initial, section_key=CLOCK_SECTION)
                async with bundle[1].transaction("fixture") as scope:
                    await access.insert(scope, TimePublicationRow(initial.publication_id,
                        PublicationTimeState(publication=initial, state=TimeClockState(point=end)).model_dump_json()))
                    context = builder.build(batch, scope=scope.read_scope, resolved_dependencies=(), section_sources=(source,))
                    result = await handler.validate(section, context)
                    self.assertIsInstance(result, TimeSectionRefused)
                    assert isinstance(result, TimeSectionRefused)
                    self.assertEqual(tuple(issue.code for issue in result.diagnostics), (Code.STATE_MISMATCH,))
                    self.assertEqual(result.diagnostics[0].observed, end)
                    # An invalid internal invocation demonstrates the independent operation/state checks.
                    mixed = await handler.validate(section, replace(context, operation_id="different"))
                    assert isinstance(mixed, TimeSectionRefused)
                    self.assertEqual(tuple(issue.code for issue in mixed.diagnostics),
                        (Code.OPERATION_MISMATCH, Code.STATE_MISMATCH))
                    self.assertIs(mixed.category, Outcome.REJECTED)
                    other = WorldPublicationRef(world_uid=initial.world_uid, publication_id="other",
                        pack_hash=initial.pack_hash, snapshot_head=None, active_timeline_id="branch", gameplay_started=True)
                    # Reading the old source under this query would fault; comparison must be skipped.
                    mismatched = await handler.validate(section, replace(context, expected_world=other))
                    assert isinstance(mismatched, TimeSectionRefused)
                    self.assertEqual(tuple(issue.code for issue in mismatched.diagnostics),
                        (Code.PUBLICATION_MISMATCH, Code.TIMELINE_MISMATCH))
                    self.assertIs(mismatched.category, Outcome.CONFLICT)
                    matching_proposal = TimeAdvanceProposal(operation_id="op", base=TimeCapture(publication=initial, point=end),
                        interval=TimeInterval(start=end, end=TimePoint(world_uid="w1", timeline_id="t1", seconds=2, nanoseconds=5)))
                    matching = TimeAdvanceSection(header=section.header,
                        patches=(TimeAdvancePatch(header=patch.header, proposal=matching_proposal),))
                    self.assertIsInstance(await handler.validate(matching, context), SectionAccepted)
                    row = await access.one(scope, "SELECT COUNT(*) AS n FROM time_snapshot_states")
                    self.assertEqual(row["n"], 0)
        run_async(check())
