"""Real public apply with both Time rows; admitted initial payload is a fixture."""

import sqlite3
import unittest

from app.application.time.encoding.historyCodec import TimeHistoryCodec
from app.composition.snapshotTime.contracts import TimeSnapshotApplyResult
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind, OperationPhase
from app.dataModel.time.storage.state import PublicationTimeState, TimeClockState, StoredTimeState
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef
from app.dataModel.worldSnapshot.sections.retention import SectionStateRetention
from app.dataModel.worldSnapshot.metadata.envelope import WorldSnapshotMetadata
from app.dataModel.worldSnapshot.results.apply import SnapshotCommitRefs
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.time.storage.state import CLOCK_SECTION
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from app.db.models.timeStates import TimePublicationRow, TimeSnapshotRow
from app.encoding.canonicalCodec import content_digest
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.snapshotCore.support.artifactFixtures import preparing, close_preparation
from tests.time.publicApplyFixture import make_time_apply, TIME_TEST_BINDING
from tests.time.test_public_apply import batch


class TimePublicWriterTests(unittest.TestCase):
    def test_commit_original_history_and_reopen_replay(self):
        async def check():
            async with live_database() as bundle:
                db, commits, world, players, history, _ = bundle
                await db.validate_schema([TimeSnapshotRow, TimeSnapshotHistoryRow])
                initial = await live_started(bundle)
                request = batch(initial)
                patch = request.sections[0].patches[0]
                async with commits.transaction("fixture") as scope:
                    stored = PublicationTimeState(publication=initial, state=TimeClockState(point=patch.proposal.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, stored.model_dump_json()))
                service, operations = make_time_apply(commits, world, players, history)
                lease = await preparing(bundle, request.operation_id)
                await close_preparation(bundle, lease, ready=True)
                result = await service.apply(request)
                self.assertIs(type(result), TimeSnapshotApplyResult)
                self.assertIs(result.category, Outcome.COMMITTED)
                assert result.committed is not None
                target = result.committed.world_snapshot.snapshot_id
                async with commits.read_scope() as scope:
                    row = await world._access.one_row(scope, TimeSnapshotHistoryRow,
                        "SELECT * FROM time_snapshot_history WHERE snapshot_id=?", (target,))
                    state = await world._access.one_row(scope, TimeSnapshotRow,
                        "SELECT * FROM time_snapshot_states WHERE snapshot_id=?", (target,))
                assert row is not None and state is not None
                self.assertEqual(row.operation_id, request.operation_id)
                self.assertEqual(row.checksum, content_digest(row.payload).hex())
                self.assertEqual(TimeHistoryCodec(TIME_TEST_BINDING.limits).decode(row.payload), patch)
                self.assertEqual(StoredTimeState.model_validate_json(state.payload).state.point, patch.proposal.interval.end)
                record = await operations.read(request.operation_id)
                assert record is not None
                self.assertIs(record.phase, OperationPhase.TERMINAL)
                async with live_database(db.path, seed=False) as reopened:
                    replay, replay_operations = make_time_apply(*reopened[1:5])
                    self.assertEqual(await replay.apply(request), result)
                    self.assertEqual(await reopened[2].read("w1"), result.committed.publication)
                    async with reopened[1].read_scope() as scope:
                        rows = await reopened[2]._access.all_rows(scope, TimeSnapshotHistoryRow,
                            "SELECT * FROM time_snapshot_history")
                    self.assertEqual(rows, [row])
                    next_request = batch(result.committed.publication, operation="next", seconds=1, turn=2)
                    lease = await preparing(reopened, "next")
                    await close_preparation(reopened, lease, ready=True)
                    next_result = await replay.apply(next_request)
                    self.assertIs(next_result.category, Outcome.COMMITTED)
                    assert next_result.committed is not None
                    # A prepared retained-state fixture: head differs from the clock source.
                    source_ref = SectionStateRef(snapshot=next_result.committed.world_snapshot,
                        section_key=CLOCK_SECTION, format_version=1)
                    parent = next_result.committed.publication
                    child = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="inherited")
                    inherited = WorldPublicationRef(world_uid="w1", publication_id="inherited-publication",
                        pack_hash=parent.pack_hash, snapshot_head=child, active_timeline_id="t1", gameplay_started=True)
                    await replay_operations.claim_publication(OperationKind.SNAPSHOT_APPLY, "inherit", "w1", "a" * 64, "b" * 64)
                    async with reopened[1].transaction("inherit") as scope:
                        await reopened[4].append(scope, WorldSnapshotMetadata(ref=child, parent=parent.snapshot_head,
                            operation_id="inherit", turn_id=3, created_at="2026-10-30T00:00:00.000000Z",
                            envelope_format_version=1, base_pack_hash="d" * 64,
                            states=(SectionStateRetention(state=source_ref, artifacts=()),), history=()), ())
                        await reopened[2].compare_append(scope, parent, inherited)
                        await replay_operations.record_terminal(scope, TimeSnapshotApplyResult(category=Outcome.COMMITTED,
                            operation_id="inherit", request_fingerprint="b" * 64, diagnostics=(),
                            committed=SnapshotCommitRefs(world_snapshot=child, player_snapshots=(), publication=inherited)))
                    self.assertNotEqual(inherited.snapshot_head, source_ref.snapshot)
                    inherited_request = batch(inherited, operation="after-inherited", seconds=2, turn=4)
                    lease = await preparing(reopened, inherited_request.operation_id)
                    await close_preparation(reopened, lease, ready=True)
                    inherited_result = await replay.apply(inherited_request)
                    self.assertIs(inherited_result.category, Outcome.COMMITTED)
        run_async(check())

    def test_second_insert_failure_rolls_back_first(self):
        async def check():
            async with live_database() as bundle:
                db, commits, world, _, _, _ = bundle
                initial = await live_started(bundle)
                request = batch(initial)
                async with commits.transaction("fixture") as scope:
                    stored = PublicationTimeState(publication=initial,
                        state=TimeClockState(point=request.sections[0].patches[0].proposal.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, stored.model_dump_json()))
                async with db.transaction():
                    await db.conn.execute("CREATE TRIGGER reject_time_history BEFORE INSERT ON time_snapshot_history "
                        "BEGIN SELECT RAISE(ABORT, 'test second insert failure'); END")
                service, operations = make_time_apply(*bundle[1:5])
                lease = await preparing(bundle, request.operation_id)
                await close_preparation(bundle, lease, ready=True)
                with self.assertRaises(sqlite3.IntegrityError):
                    await service.apply(request)
                async with commits.read_scope() as scope:
                    self.assertEqual(await world._access.all_rows(scope, TimeSnapshotRow,
                        "SELECT * FROM time_snapshot_states"), [])
                    self.assertEqual(await world._access.all_rows(scope, TimeSnapshotHistoryRow,
                        "SELECT * FROM time_snapshot_history"), [])
                record = await operations.read(request.operation_id)
                assert record is not None
                self.assertIsNone(record.terminal)
                self.assertEqual(await world.read("w1"), initial)
        run_async(check())
