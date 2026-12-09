"""Public Snapshot apply, durable Time refusal and exact replay on SQLite."""

import unittest
from dataclasses import replace

from app.application.publication.errors import PublicationInfrastructureError
from app.application.time.integration.errors import TimeCommitInfrastructureError
from app.composition.snapshotTime.contracts import TimePatchSet, TimeSnapshotApplyResult
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationPhase
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.patch.sections.section import SectionHeader
from app.dataModel.time.changes.advance import TimeAdvanceProposal
from app.dataModel.time.changes.section import TimeAdvancePatch, TimeAdvanceSection
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.results.commit import TimeCommitFaultCode, TimeCommitIssueCode, TimeCommitRelationIssue
from app.dataModel.time.storage.state import CLOCK_SECTION, PublicationTimeState, TimeClockState
from app.dataModel.time.values.interval import TimeInterval
from app.dataModel.time.values.point import TimePoint
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.db.models.timeStates import TimePublicationRow
from app.db.repositories.sqlite.snapshotCore.operations.terminalCodec import StoredTerminalCodec
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.time.publicApplyFixture import make_time_apply, TIME_TEST_BINDING
from tests.time.test_snapshot_handler import ForbiddenWrite


def batch(publication: WorldPublicationRef, *, operation: str = "op", seconds: int = 0, turn: int = 1) -> TimePatchSet:
    start = TimePoint(world_uid=publication.world_uid, timeline_id="t1", seconds=seconds, nanoseconds=5)
    end = TimePoint(world_uid=publication.world_uid, timeline_id="t1", seconds=seconds + 1, nanoseconds=5)
    patch = TimeAdvancePatch(header=PatchHeader(ref=PatchRef(operation_id=operation, section_key=CLOCK_SECTION,
        ordinal=0), format_version=1, depends_on=(), artifacts=()),
        proposal=TimeAdvanceProposal(operation_id=operation, base=TimeCapture(publication=publication, point=start),
            interval=TimeInterval(start=start, end=end)))
    section = TimeAdvanceSection(header=SectionHeader(key=CLOCK_SECTION, format_version=1, depends_on=()), patches=(patch,))
    return TimePatchSet(format_version=1, operation_id=operation, preparation_fingerprint="a" * 64,
        world_uid=publication.world_uid, timeline_id="t1", turn_id=turn, expected_world=publication,
        expected_players=(), sections=(section,))


class TimePublicApplyTests(unittest.TestCase):
    def test_durable_refusal_replays_without_payload_read_after_reopen(self):
        async def check():
            async with live_database() as bundle:
                db, commits, world, players, history, _ = bundle
                initial = await live_started(bundle)
                service, operations = make_time_apply(commits, world, players, history)
                request = batch(initial)
                observed = request.sections[0].patches[0].proposal.interval.end
                stored = PublicationTimeState(publication=initial, state=TimeClockState(point=observed))
                async with commits.transaction("fixture") as scope:
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, stored.model_dump_json()))
                result = await service.apply(request)
                self.assertIs(type(result), TimeSnapshotApplyResult)
                self.assertIs(result.category, Outcome.CONFLICT)
                self.assertIsNone(result.committed)
                issue = result.diagnostics[0]
                self.assertIs(type(issue), TimeCommitRelationIssue)
                assert isinstance(issue, TimeCommitRelationIssue)
                self.assertIs(issue.code, TimeCommitIssueCode.STATE_MISMATCH)
                self.assertEqual(issue.observed, observed)
                self.assertEqual(issue.request.proposal, request.sections[0].patches[0].proposal)
                record = await operations.read("op")
                assert record is not None
                self.assertIs(type(record), TIME_TEST_BINDING.record_model)
                self.assertIs(record.phase, OperationPhase.TERMINAL)
                self.assertEqual(record.terminal, result)
                self.assertEqual(await world.read("w1"), initial)
                async with db.transaction():
                    await db.conn.execute("DROP TRIGGER time_publication_states_no_update")
                    await db.conn.execute("UPDATE time_publication_states SET payload='broken'")
                async with live_database(db.path, seed=False) as reopened:
                    replay_service, replay_operations = make_time_apply(*reopened[1:5], ForbiddenWrite())
                    replayed = await replay_service.apply(request)
                    self.assertEqual(replayed, result)
                    self.assertIs(type(replayed.diagnostics[0]), TimeCommitRelationIssue)
                    replay_record = await replay_operations.read("op")
                    assert replay_record is not None
                    self.assertEqual(replay_record.terminal, result)
                codec = StoredTerminalCodec(binding=TIME_TEST_BINDING)
                row = codec.encode(result)
                self.assertEqual(codec.decode(row), result)
                for corrupt in (replace(row, format_version=2), replace(row, outcome_checksum="0" * 64),
                                replace(row, operation_id="different")):
                    with self.assertRaises(PublicationInfrastructureError):
                        codec.decode(corrupt)
        run_async(check())

    def test_missing_required_payload_never_becomes_terminal_refusal(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, operations = make_time_apply(*bundle[1:5], ForbiddenWrite())
                with self.assertRaises(TimeCommitInfrastructureError) as caught:
                    await service.apply(batch(initial))
                self.assertIs(caught.exception.issues[0].code, TimeCommitFaultCode.REQUIRED_STATE_MISSING)
                record = await operations.read("op")
                assert record is not None
                self.assertIsNone(record.terminal)
                self.assertIsNot(record.phase, OperationPhase.TERMINAL)
                self.assertEqual(await bundle[2].read("w1"), initial)
        run_async(check())
