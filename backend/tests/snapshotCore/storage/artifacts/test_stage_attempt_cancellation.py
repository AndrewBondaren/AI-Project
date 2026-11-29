"""Full claim cancellation against real SQLite authority and release facts."""
import asyncio
import unittest
from unittest.mock import patch

from app.application.artifacts.errors import ArtifactLiveDrainError
from app.application.publication.errors import UnknownCommitOutcome
from app.dataModel.artifacts.staging.stageAttempt import StageBinding, StageBeginInput
from app.db.models.artifacts.stageAttemptRows import StageReleaseRow
from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from tests.snapshotCore.support.artifactFixtures import adapters, descriptor, preparing
from tests.snapshotCore.support.fixtures import live_database, run_async


class StageAttemptCancellationTests(unittest.TestCase):
    def test_body_unknown_survives_parent_cancel_after_confirmed_release(self):
        async def check():
            async with live_database() as bundle:
                store, drain, permit = await self.setup_store(bundle)
                release = store._release_acquired
                committed, proceed = asyncio.Event(), asyncio.Event()
                body_error = UnknownCommitOutcome("body outcome unknown")
                claims = []

                async def delayed(row):
                    await release(row)
                    committed.set()
                    await proceed.wait()

                async def owner():
                    async with store.claim_stage(permit) as claim:
                        claims.append(claim)
                        raise body_error

                with patch.object(store, "_release_acquired", delayed):
                    task = asyncio.create_task(owner())
                    await committed.wait()
                    task.cancel()
                    await asyncio.sleep(0)
                    self.assertFalse(task.done())
                    proceed.set()
                    with self.assertRaises(UnknownCommitOutcome) as caught:
                        await task
                self.assertIs(caught.exception, body_error)
                self.assertTrue(claims[0].closing)
                await self.assert_drained(store, drain, permit, True)
                async with store._scopes.read_scope() as scope:
                    rows = await store._access.all_rows(scope, StageReleaseRow,
                        "SELECT * FROM artifact_stage_releases WHERE operation_id=?",
                        (permit.binding.lease.operation_id,))
                    self.assertEqual(len(rows), 1)
                    self.assertEqual(rows[0].claim_id, claims[0].acquisition.claim_id)
        run_async(check())

    async def setup_store(self, bundle):
        lease = await preparing(bundle)
        catalog, _ = adapters(bundle)
        drain = SqliteStageExecutionDrain(catalog._scopes.access)
        store = SqliteStageAttemptStore(catalog._scopes, bundle[-1], catalog, stage_drain=drain)
        result = await store.begin(StageBeginInput(binding=StageBinding(
            stage_id="cancel-stage", lease=lease, artifact=descriptor())))
        return store, drain, result.permit

    async def assert_drained(self, store, drain, permit, expected):
        async with store._scopes.read_scope() as scope:
            self.assertEqual(await drain.is_drained(scope, permit.binding.lease.operation_id), expected)

    def test_repeated_parent_cancel_joins_single_cleanup_child(self):
        async def check():
            async with live_database() as bundle:
                store, drain, permit = await self.setup_store(bundle)
                release = store._release_acquired
                entered, proceed = asyncio.Event(), asyncio.Event()
                calls = []
                async def delayed(row):
                    calls.append(asyncio.current_task())
                    entered.set()
                    await proceed.wait()
                    await release(row)
                async def owner():
                    async with store.claim_stage(permit):
                        pass
                with patch.object(store, "_release_acquired", delayed):
                    task = asyncio.create_task(owner())
                    await entered.wait()
                    task.cancel()
                    await asyncio.sleep(0)
                    task.cancel()
                    await asyncio.sleep(0)
                    self.assertFalse(task.done())
                    proceed.set()
                    with self.assertRaises(asyncio.CancelledError):
                        await task
                self.assertEqual(len(calls), 1)
                await self.assert_drained(store, drain, permit, True)
                async with store._scopes.read_scope() as scope:
                    rows = await store._access.all_rows(scope, StageReleaseRow,
                        "SELECT * FROM artifact_stage_releases WHERE operation_id=?",
                        (permit.binding.lease.operation_id,))
                    self.assertEqual(len(rows), 1)
        run_async(check())

    def test_direct_child_cancel_before_release_keeps_claim_pending(self):
        async def check():
            async with live_database() as bundle:
                store, drain, permit = await self.setup_store(bundle)
                async def cancelled(row):
                    raise asyncio.CancelledError
                with patch.object(store, "_release_acquired", cancelled):
                    with self.assertRaises(ArtifactLiveDrainError):
                        async with store.claim_stage(permit):
                            pass
                await self.assert_drained(store, drain, permit, False)
        run_async(check())

    def test_direct_child_cancel_after_commit_confirms_exact_release(self):
        async def check():
            async with live_database() as bundle:
                store, drain, permit = await self.setup_store(bundle)
                release = store._release_acquired
                async def cancelled(row):
                    await release(row)
                    raise asyncio.CancelledError
                with patch.object(store, "_release_acquired", cancelled):
                    with self.assertRaises(asyncio.CancelledError):
                        async with store.claim_stage(permit):
                            pass
                await self.assert_drained(store, drain, permit, True)
        run_async(check())

    def test_unknown_acquire_never_dispatches_or_compensates(self):
        async def check():
            async with live_database() as bundle:
                store, drain, permit = await self.setup_store(bundle)
                acquire = store._acquire
                async def lost_ack(value, claim_id):
                    await acquire(value, claim_id)
                    raise UnknownCommitOutcome("injected lost acquisition ACK")
                with patch.object(store, "_acquire", lost_ack):
                    with self.assertRaises(UnknownCommitOutcome):
                        async with store.claim_stage(permit):
                            self.fail("unknown acquisition dispatched")
                await self.assert_drained(store, drain, permit, False)
        run_async(check())

    def test_unknown_release_is_not_reported_as_success(self):
        async def check():
            async with live_database() as bundle:
                store, drain, permit = await self.setup_store(bundle)
                release = store._release_acquired
                async def lost_ack(row):
                    await release(row)
                    raise UnknownCommitOutcome("injected lost release ACK")
                with patch.object(store, "_release_acquired", lost_ack):
                    with self.assertRaises(UnknownCommitOutcome):
                        async with store.claim_stage(permit):
                            pass
                # Independent observation may confirm X, but the failed call did not.
                await self.assert_drained(store, drain, permit, True)
        run_async(check())
