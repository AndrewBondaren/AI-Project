"""CALL membership must be admitted before ownership, including concurrent writes."""

import json
import sqlite3
import tempfile
import unittest
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import (
    CheckpointChanged, CheckpointVersion, CloseReceipt, OwnershipConflict, RestoreFailure,
)
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.errors.callBindingIssue import CallBindingCode
from app.dataModel.engine.dag.invocations.record import FailedOutcome, InvocationGraph
from app.db.repositories.sqlite.dagExecutions.executionStore import SQLiteExecutionStore
from tests.dag_typing.invocations import test_input_wait as waits, test_world_calls as world
from tests.dag_typing.invocations.test_protected_values import EXECUTION, REVISION, compiled


class ClaimCheckpointTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "claims.sqlite"
        self.store, self.peer = self.connect(), self.connect()
        migration = Path(__file__).resolve().parents[4] / "app/db/migrations/0001_initial.sql"
        schema = migration.read_text(encoding="utf-8")
        start = schema.index("CREATE TABLE IF NOT EXISTS dag_executions (")
        self.store.db.execute(schema[start:schema.index(";", start)])
        self.executor, self.plan = compiled(world.Group)
        owner = InvocationCoordinator.create(self.plan, EXECUTION, REVISION, world.Group.id, 4, world.Payload())
        graph = owner.graph
        root = graph.records[graph.root]
        owner.begin(root)
        owner.accept(root, await world.Group().start(world.Payload()))
        self.good = CheckpointCodec.encode(graph)
        del graph.records[owner.ready()[-1].invocation_id]
        self.damaged = CheckpointCodec.encode(graph)

    def connect(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        return SQLiteExecutionStore(db)

    def row(self):
        return self.peer.db.execute("SELECT * FROM dag_executions WHERE execution_id=?", (EXECUTION,)).fetchone()

    def replace_blob(self, blob, *, version=CheckpointVersion.ACTIVE, advance=0):
        with self.peer.db as db:
            db.execute("UPDATE dag_executions SET schema_version=?,checkpoint_blob=?,checksum=?,revision=revision+? "
                       "WHERE execution_id=?", (version, blob, sha256(blob).hexdigest(), advance, EXECUTION))

    async def run_group(self, store):
        return await self.executor.run_invocation(self.plan, EXECUTION, world.Group.id, REVISION, store,
                                                  owner="test", workers=1, invocation_limit=4)

    async def test_initial_failure_never_takes_ownership(self):
        for store in (MemoryExecutionStore(), self.store):
            with self.subTest(store=type(store).__name__):
                await store.create(EXECUTION, self.damaged)
                def state():
                    return replace(store._entries[EXECUTION]) if isinstance(store, MemoryExecutionStore) else self.row()
                before = state()
                with patch.object(store, "claim", side_effect=AssertionError), patch.object(world.Group, "resume") as resume:
                    with self.assertRaises(RestoreFailure) as failure:
                        await self.run_group(store)
                self.assertIn(CallBindingCode.MISSING, [issue.code for issue in failure.exception.issues])
                resume.assert_not_called()
                self.assertEqual(state(), before)

    async def test_legacy_group_and_legacy_fresh_execution_after_reopen(self):
        await self.store.create(EXECUTION, self.good)
        legacy = json.loads(self.good)
        for item in legacy["records"].values():
            item.pop("accepted_call", None)
        self.replace_blob(json.dumps(legacy).encode(), version=2)
        self.store.db.close()
        reopened = self.connect()
        before = self.row()
        with self.assertRaises(RestoreFailure):
            await self.run_group(reopened)
        self.assertEqual(before, self.row())
        fresh = InvocationCoordinator.create(self.plan, EXECUTION, REVISION, world.Group.id, 4, world.Payload())
        self.replace_blob(CheckpointCodec.encode(fresh.graph), version=2)
        result = await self.run_group(reopened)
        self.assertEqual(world.Text.model_validate_json(result.terminal).text, "joined")
        self.assertEqual((await self.peer.load(EXECUTION)).version, CheckpointVersion.ACTIVE)

    async def test_snapshot_changed_before_claim_does_not_advance_fence(self):
        await self.store.create(EXECUTION, self.good)
        for blob, advance, version in ((self.damaged, 0, 5), (self.good, 1, 5), (self.good, 0, 2)):
            with self.subTest(advance=advance, version=version):
                checked = await self.store.load(EXECUTION)
                self.replace_blob(blob, version=version, advance=advance)
                winner = self.row()
                with self.assertRaises(CheckpointChanged):
                    await self.store.claim(EXECUTION, "stale", 60, expected=checked)
                self.assertEqual(winner, self.row())

    async def test_race_rechecks_winner_before_and_after_claim(self):
        await self.store.create(EXECUTION, self.good)
        claim = self.store.claim
        for after in (False, True):
            with self.subTest(after=after):
                self.replace_blob(self.good)
                fence = self.row()[4]
                async def racing_claim(*args, **kwargs):
                    if not after:
                        self.replace_blob(self.damaged, advance=1)
                    token = await claim(*args, **kwargs)
                    self.replace_blob(self.damaged, advance=1)
                    return token
                with patch.object(self.store, "claim", racing_claim), patch.object(world.Transform, "execute") as execute:
                    with self.assertRaises(RestoreFailure):
                        await self.run_group(self.store)
                execute.assert_not_called()
                self.assertIsNone(self.row()[3])
                self.assertEqual(self.row()[4], fence + int(after))
                self.assertEqual((await self.peer.load(EXECUTION)).blob, self.damaged)

    async def test_lost_lease_cannot_read_as_owner_or_release_winner(self):
        await self.store.create(EXECUTION, self.good)
        checked = await self.store.load(EXECUTION)
        token = await self.store.claim(EXECUTION, "old", 60, expected=checked)
        with self.peer.db as db:
            db.execute("UPDATE dag_executions SET lease_until=0")
        with self.assertRaises(OwnershipConflict):
            await self.store.load_claimed(token)
        winner = await self.peer.claim(EXECUTION, "next", 60, expected=checked)
        with self.assertRaises(OwnershipConflict):
            await self.store.release(token)
        self.assertEqual(await self.peer.load_claimed(winner), checked)

    async def test_create_loser_checks_actual_identity_snapshot_before_claim(self):
        settings = InvocationOptions(self.store, 1, 4, identity_required=True)
        with patch.object(world, "InvocationOptions", return_value=settings):
            engine = world.runtime(entry=world.Group, store=self.store)

        create = self.store.create

        async def lost_create(key, blob):
            await self.peer.create(key, self.damaged)
            await create(key, blob)

        with patch.object(self.store, "create", lost_create), patch.object(self.store, "claim") as claim:
            with self.assertRaises(RestoreFailure):
                await engine.run(EXECUTION, TaskType.INTENT_DETECTION, max_passes=1, options=waits.OPTIONS)
            claim.assert_not_called()
        self.assertEqual(self.row()[4], 0)
        self.assertEqual((await self.peer.load(EXECUTION)).blob, self.damaged)

    async def test_cancel_after_claim_preserves_group_and_prevents_input(self):
        session = waits.Session("a")
        engine = world.runtime(store=self.store, counter=waits.Ask, counter_wait=waits.CHOICE, interaction=session)
        await engine.run(EXECUTION, TaskType.INTENT_DETECTION, max_passes=1, options=waits.OPTIONS)
        before = await self.store.load(EXECUTION)
        graph = before.checked_graph()
        group = graph.records[graph.root].accepted_call
        self.assertIsNotNone(group)
        wait_id = waits.WaitId("pick")
        claim = self.store.claim

        async def cancel_after_claim(*args, **kwargs):
            token = await claim(*args, **kwargs)
            self.assertTrue(await self.peer.cancel_child(EXECUTION, before.revision, wait_id))
            return token

        request = waits.ResumeInput[world.Count](wait_id=wait_id, request_id="late",
                                                 expected_revision=3, payload=world.Count(value=7))
        with patch.object(self.store, "claim", cancel_after_claim), patch.object(session, "authorize") as authorize:
            with self.assertRaises(waits.InputConflict):
                await engine.accept_input(EXECUTION, request)
            authorize.assert_not_called()
        saved = await self.peer.load(EXECUTION)
        self.assertEqual(saved.revision, before.revision + 1)
        latest = saved.checked_graph()
        self.assertEqual(latest.records[graph.root].accepted_call, group)
        self.assertIsNone(latest.waits[wait_id].accepted)

    async def test_old_and_new_terminal_envelopes_reopen_without_dispatch(self):
        await self.store.create(EXECUTION, self.good)
        token = await self.store.claim(EXECUTION, "old", 60, expected=await self.store.load(EXECUTION))
        intent = await self.store.record_stop_intent(token, 0, FailedOutcome(diagnostic="done"))
        self.assertEqual((await self.peer.load(EXECUTION)).version, CheckpointVersion.STOPPING)
        final = await self.store.finalize(token, 1, CloseReceipt(intent.store_id, EXECUTION, 1))
        self.assertEqual(final.version, CheckpointVersion.FINAL)
        self.assertEqual(await self.connect().load(EXECUTION), final)
        for version, revision in ((3, 1), (4, 2)):
            with self.peer.db as db:
                db.execute("UPDATE dag_executions SET schema_version=?,revision=?", (version, revision))
            restored = await self.connect().load(EXECUTION)
            self.assertEqual(restored.stop_intent, intent)
            self.assertEqual(restored.final_revision, 2 if version == 4 else None)

    async def test_waiting_child_loss_blocks_recovery_input_and_cancellation(self):
        session = waits.Session("a")
        engine = world.runtime(store=self.store, counter=waits.Ask, counter_wait=waits.CHOICE, interaction=session)
        await engine.run(EXECUTION, TaskType.INTENT_DETECTION, max_passes=1, options=waits.OPTIONS)
        graph = InvocationGraph.model_validate_json((await self.store.load(EXECUTION)).blob)
        wait_id = waits.WaitId("pick")
        del graph.records[graph.waits[wait_id].invocation_id]
        self.replace_blob(CheckpointCodec.encode(graph))
        before = self.row()
        request = waits.ResumeInput[world.Count](wait_id=wait_id, request_id="first",
                                                 expected_revision=3, payload=world.Count(value=7))
        with patch.object(self.store, "claim", side_effect=AssertionError), patch.object(session, "authorize") as auth:
            with self.assertRaises(RestoreFailure):
                await engine.resume(EXECUTION, max_passes=1, options=waits.OPTIONS)
            with self.assertRaises(RestoreFailure):
                await engine.accept_input(EXECUTION, request)
            with self.assertRaises(RestoreFailure):
                await self.store.cancel_child(EXECUTION, before[2], wait_id)
            auth.assert_not_called()
        self.assertEqual(before, self.row())
