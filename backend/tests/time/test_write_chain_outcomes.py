"""Publication failure seams exercised through the complete Time CALL chain."""
import unittest
from unittest.mock import patch
from app.composition.snapshotTime.contracts import TimeSnapshotApplyResult
from app.composition.snapshotTime.nodeContracts import TimeWriteChangesOutput
from app.dataModel.time.storage.state import PublicationTimeState, TimeClockState
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.dataModel.worldSnapshot.results.publication import WorldCasMismatch, ObservedPublication
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.db.models.timeStates import TimePublicationRow, TimeSnapshotRow
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.time.publicApplyFixture import make_time_apply_graph
from tests.time.test_write_chain import run_chain
from tests.time.test_write_chain_sqlite import explicit_input, ready


class WriteChainOutcomeTests(unittest.TestCase):
    def test_cas_rollback_unknown_and_postcommit_cancel(self):
        async def check(mode):
            async with live_database() as bundle:
                db, commits, world, _, _, _ = bundle
                initial = await live_started(bundle)
                value, _ = explicit_input(initial)
                async with commits.transaction("fixture") as scope:
                    payload = PublicationTimeState(publication=initial, state=TimeClockState(point=value.request.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, payload.model_dump_json()))
                service, operations, staging = make_time_apply_graph(*bundle[1:5])
                await ready(staging, value)
                real_commit = commits.driver.commit

                async def mismatch(scope, expected, target):
                    self.assertEqual(len(await world._access.all_rows(scope, TimeSnapshotHistoryRow,
                        "SELECT * FROM time_snapshot_history")), 1)
                    observed = WorldPublicationRef(world_uid=expected.world_uid, publication_id="competing",
                        pack_hash=expected.pack_hash, snapshot_head=expected.snapshot_head,
                        active_timeline_id=expected.active_timeline_id, gameplay_started=True)
                    return WorldCasMismatch("op", expected, observed, ObservedPublication("competing", "other"), ("publication_id",))

                async def cancelled_ack(conn):
                    async with conn.execute("SELECT operation_id FROM publication_outcomes WHERE operation_id='op'") as cursor:
                        present = await cursor.fetchone() is not None
                    cancelled = await real_commit(conn)
                    return present or cancelled

                async def failed_rollback(conn):
                    raise OSError("injected rollback acknowledgement failure")

                if mode == "unknown":
                    async with db.transaction():
                        await db.conn.execute("CREATE TRIGGER reject_time_history BEFORE INSERT ON time_snapshot_history "
                            "BEGIN SELECT RAISE(ABORT, 'test write failure'); END")
                    seam = patch.object(commits.driver, "rollback", failed_rollback)
                elif mode == "cancel":
                    seam = patch.object(commits.driver, "commit", cancelled_ack)
                else:
                    seam = patch.object(world, "compare_append", mismatch)
                with seam:
                    _, graph = await run_chain(value, service)
                root = graph.records[graph.root]
                self.assertEqual(root.status, {"cas": "SUCCEEDED", "unknown": "FAILED", "cancel": "CANCELLED"}[mode])
                if mode == "cas":
                    result = TimeWriteChangesOutput.model_validate_json(root.terminal_payload()).value
                    self.assertIsInstance(result, TimeSnapshotApplyResult)
                    assert isinstance(result, TimeSnapshotApplyResult)
                    self.assertIs(result.category, Outcome.CONFLICT)
                    record = await operations.read("op")
                    self.assertEqual(record.terminal, result)
                else:
                    self.assertIsNone(root.terminal)
                async with live_database(db.path, seed=False) as reopened:
                    replay, ledger, _ = make_time_apply_graph(*reopened[1:5])
                    record = await ledger.read("op")
                    assert record is not None
                    if mode == "unknown":
                        self.assertIsNone(record.terminal)
                    if mode == "cancel":
                        # Fresh root may repeat pure CALLs; durable apply replay repeats no effects/readiness.
                        _, replay_graph = await run_chain(value, replay)
                        result = TimeWriteChangesOutput.model_validate_json(replay_graph.records[replay_graph.root].terminal_payload()).value
                        assert isinstance(result, TimeSnapshotApplyResult)
                        self.assertIs(result.category, Outcome.COMMITTED)
                        self.assertEqual(record.terminal, result)
                    else:
                        self.assertEqual(await reopened[2].read("w1"), initial)
                    async with reopened[1].read_scope() as scope:
                        for model, table in ((TimeSnapshotRow, "time_snapshot_states"), (TimeSnapshotHistoryRow, "time_snapshot_history")):
                            rows = await reopened[2]._access.all_rows(scope, model, f"SELECT * FROM {table}")
                            self.assertEqual(len(rows), 1 if mode == "cancel" else 0)
        for mode in ("cas", "unknown", "cancel"):
            with self.subTest(mode=mode):
                run_async(check(mode))
