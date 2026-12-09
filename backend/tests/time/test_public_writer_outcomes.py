"""Publication-owned cancellation/unknown outcomes with the real Time participant."""

import asyncio
import unittest
from unittest.mock import patch

from app.application.publication.errors import UnknownCommitOutcome
from app.application.time.storage.acceptedStateReader import TimeAcceptedStateReader
from app.application.time.storage.commitBinding import TimeCommitBinding
from app.application.time.encoding.historyCodec import TimeHistoryCodec
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.results.publication import WorldCasMismatch, ObservedPublication
from app.dataModel.time.storage.state import PublicationTimeState, TimeClockState
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.db.guardedConnection import GuardedConnection
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from app.db.models.timeStates import TimePublicationRow, TimeSnapshotRow
from app.db.repositories.sqlite.timeStateReader import SqliteTimeStateReader
from app.db.repositories.sqlite.time.stateStore import SqliteTimeStateStore
from tests.snapshotCore.support.artifactFixtures import preparing, close_preparation
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.time.publicApplyFixture import make_time_apply, TIME_TEST_BINDING
from tests.time.test_public_apply import batch


class PublicWriterOutcomeTests(unittest.TestCase):
    def test_apply_refusal_and_cas_conflict_leave_no_time_rows(self):
        async def check(cas: bool):
            async with live_database() as bundle:
                _, commits, world, _, _, _ = bundle
                initial = await live_started(bundle)
                request = batch(initial)
                async with commits.transaction("fixture") as scope:
                    payload = PublicationTimeState(publication=initial,
                        state=TimeClockState(point=request.sections[0].patches[0].proposal.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, payload.model_dump_json()))
                lease = await preparing(bundle, "op")
                await close_preparation(bundle, lease, ready=True)
                required = TimeAcceptedStateReader(SqliteTimeStateReader(world._access))

                class DriftAtAppend:
                    async def read(self, value: TimeAcceptedStateRead, scope: CommitReadScope) -> TimeCapture:
                        observed = await required.read(value, scope)
                        return TimeCapture(publication=observed.publication,
                            point=request.sections[0].patches[0].proposal.interval.end)

                binding = None if cas else TimeCommitBinding(DriftAtAppend(),
                    SqliteTimeStateStore(world._access, TimeHistoryCodec(TIME_TEST_BINDING.limits)))
                service, operations = make_time_apply(*bundle[1:5], binding)

                async def mismatch(scope: CommitScope, expected: WorldPublicationRef,
                                   target: WorldPublicationRef) -> WorldCasMismatch:
                    # Fault injection at the CAS seam, after real participant writes.
                    self.assertEqual(len(await world._access.all_rows(scope, TimeSnapshotRow,
                        "SELECT * FROM time_snapshot_states")), 1)
                    self.assertEqual(len(await world._access.all_rows(scope, TimeSnapshotHistoryRow,
                        "SELECT * FROM time_snapshot_history")), 1)
                    observed = WorldPublicationRef(world_uid=expected.world_uid, publication_id="competing",
                        pack_hash=expected.pack_hash, snapshot_head=expected.snapshot_head,
                        active_timeline_id=expected.active_timeline_id, gameplay_started=expected.gameplay_started)
                    return WorldCasMismatch("op", expected, observed, ObservedPublication("competing", "other"),
                        ("publication_id",))

                if cas:
                    with patch.object(world, "compare_append", mismatch):
                        result = await service.apply(request)
                else:
                    result = await service.apply(request)
                self.assertIs(result.category, Outcome.CONFLICT)
                self.assertIsNone(result.committed)
                self.assertEqual(await world.read("w1"), initial)
                record = await operations.read("op")
                assert record is not None
                self.assertEqual(record.terminal, result)
                async with commits.read_scope() as scope:
                    self.assertEqual(await world._access.all_rows(scope, TimeSnapshotRow,
                        "SELECT * FROM time_snapshot_states"), [])
                    self.assertEqual(await world._access.all_rows(scope, TimeSnapshotHistoryRow,
                        "SELECT * FROM time_snapshot_history"), [])
        for cas in (False, True):
            with self.subTest(cas=cas):
                run_async(check(cas))

    def test_cancel_after_confirmed_commit_recovers_terminal(self):
        async def check():
            async with live_database() as bundle:
                db, commits, world, _, _, _ = bundle
                initial = await live_started(bundle)
                request = batch(initial)
                async with commits.transaction("fixture") as scope:
                    payload = PublicationTimeState(publication=initial,
                        state=TimeClockState(point=request.sections[0].patches[0].proposal.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, payload.model_dump_json()))
                lease = await preparing(bundle, "op")
                await close_preparation(bundle, lease, ready=True)
                service, _ = make_time_apply(*bundle[1:5])
                real_commit = commits.driver.commit

                async def cancelled_ack(conn: GuardedConnection) -> bool:
                    async with conn.execute("SELECT operation_id FROM publication_outcomes WHERE operation_id='op'") as cursor:
                        terminal_present = await cursor.fetchone() is not None
                    cancelled = await real_commit(conn)
                    # Inject the driver's acknowledged-cancellation signal only after actual COMMIT.
                    return terminal_present or cancelled

                with patch.object(commits.driver, "commit", cancelled_ack):
                    with self.assertRaises(asyncio.CancelledError):
                        await service.apply(request)
                async with live_database(db.path, seed=False) as reopened:
                    replay, operations = make_time_apply(*reopened[1:5])
                    result = await replay.apply(request)
                    self.assertIs(result.category, Outcome.COMMITTED)
                    record = await operations.read("op")
                    assert record is not None
                    self.assertEqual(record.terminal, result)
                    async with reopened[1].read_scope() as scope:
                        self.assertEqual(len(await reopened[2]._access.all_rows(scope, TimeSnapshotHistoryRow,
                            "SELECT * FROM time_snapshot_history")), 1)
        run_async(check())

    def test_rollback_failure_is_unknown_and_never_terminal(self):
        async def check():
            async with live_database() as bundle:
                db, commits, world, _, _, _ = bundle
                initial = await live_started(bundle)
                request = batch(initial)
                async with commits.transaction("fixture") as scope:
                    payload = PublicationTimeState(publication=initial,
                        state=TimeClockState(point=request.sections[0].patches[0].proposal.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, payload.model_dump_json()))
                lease = await preparing(bundle, "op")
                await close_preparation(bundle, lease, ready=True)
                async with db.transaction():
                    await db.conn.execute("CREATE TRIGGER reject_time_history BEFORE INSERT ON time_snapshot_history "
                        "BEGIN SELECT RAISE(ABORT, 'test write failure'); END")
                service, _ = make_time_apply(*bundle[1:5])

                async def failed_rollback(conn: GuardedConnection) -> bool:
                    raise OSError("injected rollback acknowledgement failure")

                with patch.object(commits.driver, "rollback", failed_rollback):
                    with self.assertRaises(UnknownCommitOutcome):
                        await service.apply(request)
                async with live_database(db.path, seed=False) as reopened:
                    _, operations = make_time_apply(*reopened[1:5])
                    record = await operations.read("op")
                    assert record is not None
                    self.assertIsNone(record.terminal)
                    async with reopened[1].read_scope() as scope:
                        self.assertEqual(await reopened[2]._access.all_rows(scope, TimeSnapshotRow,
                            "SELECT * FROM time_snapshot_states"), [])
                        self.assertEqual(await reopened[2]._access.all_rows(scope, TimeSnapshotHistoryRow,
                            "SELECT * FROM time_snapshot_history"), [])
        run_async(check())
