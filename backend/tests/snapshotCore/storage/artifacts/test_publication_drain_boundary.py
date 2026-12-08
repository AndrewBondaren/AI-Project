"""Publication handoff regressions for local cleanup error priority."""
import asyncio
import unittest
from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents
from contextlib import AsyncExitStack, asynccontextmanager
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from unittest.mock import AsyncMock, patch

from app.application.artifacts.errors import ArtifactLiveDrainError
from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError, UnknownCommitOutcome
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.holderStore import SqliteArtifactHolders
from app.db.models.artifacts.stageAttemptRows import StageGenerationRow
from app.db.models.artifacts.leaseRows import ArtifactWriterClaimRow
from app.dataModel.artifacts.staging.stageAttempt import StageBinding, StageBeginInput
from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
from tests.snapshotCore.support.artifactFixtures import adapters, descriptor
from tests.snapshotCore.support.fixtures import live_database, run_async, unsafe_update


class PublicationDrainBoundaryTests(unittest.TestCase):
    def test_cancel_final_recheck_rejects_new_persisted_local_and_full_claims(self):
        async def check():
            for blocker in ("local", "full"):
                with self.subTest(blocker=blocker):
                    async with live_database() as bundle, AsyncExitStack() as claims:
                        catalog, holders = adapters(bundle)
                        drain = SqliteStageExecutionDrain(catalog._scopes.access)
                        leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=drain)
                        lease = await leases.open_operation("final-guard", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                        reservation = await catalog.reserve(lease, descriptor())
                        attempts = SqliteStageAttemptStore(catalog._scopes, bundle[-1], catalog, stage_drain=drain)
                        allowed = await attempts.begin(StageBeginInput(binding=StageBinding(
                            stage_id="final-stage", lease=lease, artifact=reservation.ref)))
                        held = await holders.holders(reservation.ref)
                        transaction = leases._admission_store._transaction
                        writer_leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=drain)
                        entered = 0

                        @asynccontextmanager
                        async def inject_before_final(operation_id):
                            nonlocal entered
                            entered += 1
                            if entered == 2:
                                # The first UOW and the preliminary reads have finished.
                                # Inject an adversarial admission violation in storage;
                                # both authority readers still execute their real SQL.
                                async with catalog._scopes.read_scope() as read:
                                    self.assertTrue(await drain.is_drained(read, operation_id))
                                    self.assertFalse(await catalog._writers(read, operation_id))
                                    admission = await leases._admission_store._admission(read, operation_id)
                                self.assertFalse(admission.admission_open)
                                await unsafe_update(bundle[0], "artifact_lease_events", "event_id", admission.event_id, "admission_open", 1)
                                try:
                                    context = writer_leases.writer(reservation) if blocker == "local" else attempts.claim_stage(allowed.permit)
                                    await claims.enter_async_context(context)
                                finally:
                                    await unsafe_update(bundle[0], "artifact_lease_events", "event_id", admission.event_id, "admission_open", 0)
                            async with transaction(operation_id) as scope:
                                yield scope

                        with patch.object(leases._admission_store, "_transaction", inject_before_final), \
                             patch.object(SqliteArtifactHolderEvents, "append", wraps=SqliteArtifactHolderEvents.append) as append:
                            with self.assertRaises(OperationBusyError):
                                await leases.cancel(lease.operation_id, lease.fence)
                            self.assertEqual(entered, 2)
                            append.assert_not_called()
                        self.assertEqual(await holders.holders(reservation.ref), held)
                        self.assertIsNone((await bundle[-1].read(lease.operation_id)).terminal)
                        async with catalog._scopes.read_scope() as read:
                            if blocker == "local":
                                self.assertTrue(await catalog._writers(read, lease.operation_id))
                            else:
                                self.assertFalse(await drain.is_drained(read, lease.operation_id))
        run_async(check())

    def test_cancel_second_hold_fence_mismatch_precedes_first_release(self):
        async def check():
            async with live_database() as bundle:
                catalog, holders = adapters(bundle)
                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts,
                    stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                lease = await leases.open_operation("hold-fence", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                for ref in (descriptor("first"), descriptor("second")):
                    await catalog.reserve(lease, ref)
                record = await bundle[-1].read(lease.operation_id)
                async with catalog._scopes.read_scope() as read:
                    rows = []
                    for ref in record.leased_artifacts:
                        artifact = await catalog._find(read, ref)
                        rows.append((await SqliteArtifactHolderEvents.chain(catalog._access, read, artifact.artifact_id))[0])
                await unsafe_update(bundle[0], "artifact_holder_events", "event_id", rows[1].event_id, "fence", 2)
                try:
                    with patch.object(SqliteArtifactHolderEvents, "chain", wraps=SqliteArtifactHolderEvents.chain) as chain, \
                         patch.object(SqliteArtifactHolderEvents, "append", wraps=SqliteArtifactHolderEvents.append) as append:
                        with self.assertRaisesRegex(ValueError, "operation holds have another fence"):
                            await leases.cancel(lease.operation_id, lease.fence)
                        self.assertEqual([call.args[2] for call in chain.await_args_list], [row.artifact_id for row in rows])
                        append.assert_not_called()
                    after = await bundle[-1].read(lease.operation_id)
                    self.assertIsNone(after.terminal)
                    self.assertEqual(after.leased_artifacts, record.leased_artifacts)
                finally:
                    await unsafe_update(bundle[0], "artifact_holder_events", "event_id", rows[1].event_id, "fence", 1)
        run_async(check())

    def test_cancel_preserves_authority_read_faults_before_any_release(self):
        async def check():
            for model in (StageGenerationRow, ArtifactWriterClaimRow):
                for failed_read in (1, 2):
                    for error_type in (UnknownCommitOutcome, PublicationInfrastructureError):
                        with self.subTest(model=model.__name__, failed_read=failed_read, error=error_type.__name__):
                            async with live_database() as bundle:
                                catalog, holders = adapters(bundle)
                                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts,
                                    stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                                lease = await leases.open_operation("read-fault", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                                ref = descriptor()
                                await catalog.reserve(lease, ref)
                                before = await holders.holders(ref)
                                read = catalog._access.all_rows
                                failure = error_type("authority read failed")
                                reads = 0

                                async def fail_read(scope, row_model, *args, **kwargs):
                                    nonlocal reads
                                    if row_model is model:
                                        reads += 1
                                        if reads == failed_read:
                                            raise failure
                                    return await read(scope, row_model, *args, **kwargs)

                                with patch.object(catalog._access, "all_rows", side_effect=fail_read), \
                                     patch.object(SqliteArtifactHolderEvents, "append", wraps=SqliteArtifactHolderEvents.append) as append:
                                    with self.assertRaises(error_type) as caught:
                                        await leases.cancel(lease.operation_id, lease.fence)
                                    self.assertIs(caught.exception, failure)
                                    self.assertEqual(reads, failed_read)
                                    append.assert_not_called()
                                self.assertEqual(await holders.holders(ref), before)
                                self.assertIsNone((await bundle[-1].read(lease.operation_id)).terminal)
                                async with catalog._scopes.read_scope() as scope:
                                    admission = await leases._admission_store._admission(scope, lease.operation_id)
                                    self.assertIsNotNone(admission)
                                    self.assertFalse(admission.admission_open)
        run_async(check())

    def test_cancel_failure_after_first_release_rolls_back_all_holds(self):
        async def check():
            async with live_database() as bundle, live_database(bundle[0].path, seed=False) as peer:
                catalog, _ = adapters(bundle)
                peer_catalog, peer_holders = adapters(peer)
                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts,
                    stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                peer_leases = SqliteArtifactLeases(peer_catalog._scopes, peer[-1], peer[-1]._artifacts,
                    stage_drain=SqliteStageExecutionDrain(peer_catalog._scopes.access))
                lease = await leases.open_operation("atomic-holds", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                refs = (descriptor("first"), descriptor("second"))
                for ref in refs:
                    await catalog.reserve(lease, ref)
                before = tuple([await peer_holders.holders(ref) for ref in refs])
                append = SqliteArtifactHolderEvents.append
                failure = PublicationInfrastructureError("failed after first hold release")

                async def fail_after_release(access, scope, hold, event_kind):
                    self.assertIs(event_kind, ArtifactHolderEventKind.RELEASE)
                    await append(access, scope, hold, event_kind)
                    raise failure

                with patch.object(SqliteArtifactHolderEvents, "append", side_effect=fail_after_release) as writes:
                    with self.assertRaises(PublicationInfrastructureError) as caught:
                        await leases.cancel(lease.operation_id, lease.fence)
                    self.assertIs(caught.exception, failure)
                    self.assertEqual(writes.await_count, 1)
                self.assertEqual(tuple([await peer_holders.holders(ref) for ref in refs]), before)
                record = await peer[-1].read(lease.operation_id)
                self.assertIsNone(record.terminal)
                self.assertEqual(set(record.leased_artifacts), set(refs))
                result = await peer_leases.cancel(lease.operation_id, lease.fence)
                self.assertIsInstance(result.terminal, OperationCancelled)
                self.assertEqual(result.leased_artifacts, ())
                self.assertEqual(tuple([await peer_holders.holders(ref) for ref in refs]), ((), ()))
                self.assertEqual(await leases.cancel(lease.operation_id, lease.fence), result)
        run_async(check())

    def test_cancel_checks_all_hold_chains_before_first_release(self):
        async def check():
            async with live_database() as bundle:
                catalog, holders = adapters(bundle)
                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts,
                    stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                lease = await leases.open_operation("all-holds", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                refs = (descriptor("first"), descriptor("second"))
                for ref in refs:
                    await catalog.reserve(lease, ref)
                before = tuple([await holders.holders(ref) for ref in refs])
                chain = SqliteArtifactHolderEvents.chain
                failure = PublicationInfrastructureError("second hold chain unavailable")
                checked = []

                async def fail_second(access, scope, artifact_id):
                    checked.append(artifact_id)
                    if len(checked) == 2:
                        raise failure
                    return await chain(access, scope, artifact_id)

                with patch.object(SqliteArtifactHolderEvents, "chain", side_effect=fail_second), \
                     patch.object(SqliteArtifactHolderEvents, "append", wraps=SqliteArtifactHolderEvents.append) as append:
                    with self.assertRaises(PublicationInfrastructureError) as caught:
                        await leases.cancel(lease.operation_id, lease.fence)
                    self.assertIs(caught.exception, failure)
                    self.assertEqual(len(checked), 2)
                    append.assert_not_called()
                self.assertEqual(tuple([await holders.holders(ref) for ref in refs]), before)
                self.assertIsNone((await bundle[-1].read(lease.operation_id)).terminal)
        run_async(check())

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
                        with patch.object(leases._writer, "_release", AsyncMock(side_effect=asyncio.CancelledError)), \
                             patch.object(leases._catalog, "_writers", AsyncMock(side_effect=failure)):
                            async with catalog._scopes.read_scope() as scope:
                                claims = await catalog._writers(scope, lease.operation_id)
                            await leases._writer._cleanup(claims[0])
                self.assertIs(caught.exception.__cause__, failure)
        run_async(check())

    def test_unknown_body_survives_confirmed_cleanup_cancellation(self):
        async def check():
            async with live_database() as bundle:
                catalog, _ = adapters(bundle)
                leases = SqliteArtifactLeases(catalog._scopes, bundle[-1], bundle[-1]._artifacts, stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                lease = await leases.open_operation("drain", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                reservation = await catalog.reserve(lease, descriptor())
                cleanup = leases._writer._cleanup
                async def cancelled_after_release(claim, **kwargs):
                    await cleanup(claim, **kwargs)
                    raise asyncio.CancelledError
                unknown = UnknownCommitOutcome("body outcome unknown")
                with patch.object(leases._writer, "_cleanup", cancelled_after_release):
                    with self.assertRaises(UnknownCommitOutcome) as caught:
                        async with leases.writer(reservation):
                            raise unknown
                self.assertIs(caught.exception, unknown)
                self.assertIsInstance(caught.exception.__cause__, asyncio.CancelledError)
                async with catalog._scopes.read_scope() as scope:
                    self.assertFalse(await catalog._writers(scope, lease.operation_id))
        run_async(check())
