"""Publication handoff regressions for local cleanup error priority."""
import asyncio
import unittest
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from unittest.mock import AsyncMock, patch

from app.application.artifacts.errors import ArtifactLiveDrainError
from app.application.publication.errors import PublicationInfrastructureError, UnknownCommitOutcome
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from tests.snapshotCore.support.artifactFixtures import adapters, descriptor
from tests.snapshotCore.support.fixtures import live_database, run_async


class PublicationDrainBoundaryTests(unittest.TestCase):
    def test_full_claim_blocks_finish_cancel_and_hold_release_until_drained(self):
        from app.application.publication.errors import OperationBusyError
        from app.dataModel.artifacts.lifecycle.holders import OperationHolder
        from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled
        from app.dataModel.artifacts.staging.stageAttempt import StageBinding, StageBeginInput
        from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
        from tests.snapshotCore.support.artifactFixtures import sealed

        async def check():
            async with live_database() as bundle:
                catalog, holders = adapters(bundle)
                drain = SqliteStageExecutionDrain(catalog._scopes.access)
                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=drain)
                lease = await leases.open_operation("full", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                ref = descriptor()
                await sealed(bundle, catalog, lease, ref)
                store = SqliteStageAttemptStore(catalog._scopes, bundle[-1], catalog, stage_drain=drain)
                allowed = await store.begin(StageBeginInput(binding=StageBinding(stage_id="full", lease=lease, artifact=ref)))
                async with store.claim_stage(allowed.permit):
                    async with catalog._scopes.read_scope() as scope:
                        self.assertFalse(await catalog._writers(scope, lease.operation_id))
                    with self.assertRaises(OperationBusyError):
                        await leases.finish_preparation(lease, (ref,))
                    with self.assertRaises(OperationBusyError):
                        await asyncio.wait_for(leases.cancel(lease.operation_id, lease.fence), 2)
                    with self.assertRaises(OperationBusyError):
                        await holders.release(ref, OperationHolder(lease=lease))
                    self.assertEqual(await holders.holders(ref), (OperationHolder(lease=lease),))
                    self.assertIsNone((await bundle[-1].read(lease.operation_id)).terminal)
                cancelled = await leases.cancel(lease.operation_id, lease.fence)
                self.assertIsInstance(cancelled.terminal, OperationCancelled)
                self.assertEqual(await holders.holders(ref), ())
                self.assertEqual(await leases.cancel(lease.operation_id, lease.fence), cancelled)
        run_async(check())

    def test_cancelled_release_lookup_fault_is_drain_failure(self):
        async def check():
            async with live_database() as bundle:
                catalog, _ = adapters(bundle)
                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                lease = await leases.open_operation("drain", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                reservation = await catalog.reserve(lease, descriptor())
                failure = PublicationInfrastructureError("lookup failed")
                with self.assertRaises(ArtifactLiveDrainError) as caught:
                    async with leases.writer(reservation):
                        with patch.object(leases, "_release", AsyncMock(side_effect=asyncio.CancelledError)), \
                             patch.object(leases._catalog, "_writers", AsyncMock(side_effect=failure)):
                            async with catalog._scopes.read_scope() as scope:
                                claims = await catalog._writers(scope, lease.operation_id)
                            await leases._cleanup(claims[0])
                self.assertIs(caught.exception.__cause__, failure)
        run_async(check())

    def test_unknown_body_survives_confirmed_cleanup_cancellation(self):
        async def check():
            async with live_database() as bundle:
                catalog, _ = adapters(bundle)
                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                lease = await leases.open_operation("drain", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                reservation = await catalog.reserve(lease, descriptor())
                cleanup = leases._cleanup
                async def cancelled_after_release(claim, **kwargs):
                    await cleanup(claim, **kwargs)
                    raise asyncio.CancelledError
                unknown = UnknownCommitOutcome("body outcome unknown")
                with patch.object(leases, "_cleanup", cancelled_after_release):
                    with self.assertRaises(UnknownCommitOutcome) as caught:
                        async with leases.writer(reservation):
                            raise unknown
                self.assertIs(caught.exception, unknown)
                self.assertIsInstance(caught.exception.__cause__, asyncio.CancelledError)
                async with catalog._scopes.read_scope() as scope:
                    self.assertFalse(await catalog._writers(scope, lease.operation_id))
        run_async(check())
