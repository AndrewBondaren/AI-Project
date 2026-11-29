"""Real SQLite stage consumption and full-release correlation."""
import unittest
import asyncio
from contextlib import asynccontextmanager
from unittest.mock import patch
from app.application.artifacts.errors import ArtifactLiveDrainError
from app.application.artifacts.staging.stageAttemptErrors import ArtifactStageAdmissionRejected
from app.dataModel.artifacts.staging.stageAttempt import StageBinding, StageBeginInput, StageRecoveryInput, StageAdmissionCode
from app.db.repositories.sqlite.artifacts.access.artifactScope import SqliteArtifactScope
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
from tests.snapshotCore.support.fixtures import live_database, run_async
from tests.snapshotCore.support.artifactFixtures import adapters, descriptor, preparing
from tests.snapshotCore.support.artifactFixtures import writer_fact
from app.db.models.artifacts.stageAttemptRows import StageBindingRow
from app.application.publication.errors import PublicationInfrastructureError
from app.application.publication.errors import UnknownCommitOutcome
from app.db.models.artifacts.stageAttemptRows import StageCompletionRow


class StageAttemptStoreTests(unittest.TestCase):
    def test_constructor_rejects_drain_subclass_with_same_access_before_io(self):
        class BypassedDrain(SqliteStageExecutionDrain):
            async def is_drained(self, scope, operation_id):
                return True

        async def check():
            async with live_database() as bundle:
                catalog, _ = adapters(bundle)
                scopes = catalog._scopes
                exact = SqliteStageExecutionDrain(scopes.access)
                subtype = BypassedDrain(scopes.access)
                self.assertIs(subtype.access, exact.access)
                with (patch.object(scopes.commits, "transaction") as transaction,
                      patch.object(scopes.commits, "read_scope") as read_scope):
                    store = SqliteStageAttemptStore(scopes, bundle[-1], catalog, stage_drain=exact)
                    self.assertIs(store._drain, exact)
                    with self.assertRaisesRegex(ValueError, "stage authority"):
                        SqliteStageAttemptStore(scopes, bundle[-1], catalog, stage_drain=subtype)
                    transaction.assert_not_called()
                    read_scope.assert_not_called()
        run_async(check())

    def test_failure_after_provisional_seal_rolls_back_seal_and_completion(self):
        async def check():
            async with live_database() as bundle:
                lease = await preparing(bundle)
                catalog, _ = adapters(bundle)
                scopes = catalog._scopes
                store = SqliteStageAttemptStore(scopes, bundle[-1], catalog,
                    stage_drain=SqliteStageExecutionDrain(scopes.access))
                binding = StageBinding(stage_id="rollback-seal", lease=lease, artifact=descriptor())
                allowed = await store.begin(StageBeginInput(binding=binding))
                original = scopes.access.insert
                seen = []
                async def fail_completion(scope, row):
                    if isinstance(row, StageCompletionRow):
                        # Observe the actual seal in this same still-uncommitted UOW.
                        storage = await catalog._storage(scope, row.artifact_id)
                        self.assertEqual(storage.kind, "sealed")
                        seen.append(row)
                        raise RuntimeError("injected completion append failure")
                    await original(scope, row)
                async with store.claim_stage(allowed.permit) as claim:
                    reservation = await catalog.reserve(lease, binding.artifact)
                    await writer_fact(bundle, reservation)
                    try:
                        with patch.object(scopes.access, "insert", fail_completion):
                            with self.assertRaisesRegex(RuntimeError, "completion append"):
                                await store.seal_stage(claim, reservation)
                        self.assertEqual(len(seen), 1)
                        self.assertFalse(await catalog.is_sealed(binding.artifact))
                        async with scopes.read_scope() as scope:
                            completion = await scopes.access.one(scope,
                                "SELECT * FROM artifact_stage_completions WHERE operation_id=?", (lease.operation_id,))
                            self.assertIsNone(completion)
                        self.assertEqual(await catalog.read(binding.artifact), binding.artifact)
                    finally:
                        await writer_fact(bundle, reservation, release=True)
                outcome = await store.recover(StageRecoveryInput(binding=binding, generation=1))
                self.assertEqual(outcome.code.value, "INSUFFICIENT_EVIDENCE")
        run_async(check())

    def test_lost_seal_ack_does_not_report_success_or_erase_completion(self):
        async def check():
            async with live_database() as bundle:
                lease = await preparing(bundle)
                catalog, _ = adapters(bundle)
                scopes = catalog._scopes
                store = SqliteStageAttemptStore(scopes, bundle[-1], catalog,
                    stage_drain=SqliteStageExecutionDrain(scopes.access))
                binding = StageBinding(stage_id="unknown-seal", lease=lease, artifact=descriptor())
                allowed = await store.begin(StageBeginInput(binding=binding))
                transaction = store._transaction
                @asynccontextmanager
                async def lose_ack(operation_id):
                    async with transaction(operation_id) as scope:
                        yield scope
                    raise UnknownCommitOutcome("injected lost seal ACK")
                async with store.claim_stage(allowed.permit) as claim:
                    reservation = await catalog.reserve(lease, binding.artifact)
                    await writer_fact(bundle, reservation)
                    try:
                        with patch.object(store, "_transaction", lose_ack):
                            with self.assertRaises(UnknownCommitOutcome):
                                await store.seal_stage(claim, reservation)
                        self.assertTrue(await catalog.is_sealed(binding.artifact))
                    finally:
                        await writer_fact(bundle, reservation, release=True)
                confirmed = await store.recover(StageRecoveryInput(binding=binding, generation=1))
                self.assertEqual(confirmed.kind, "confirmed")
        run_async(check())

    def test_direct_cleanup_child_cancellation_keeps_full_claim(self):
        class CancelledRelease(SqliteStageAttemptStore):
            async def _release_acquired(self, acquisition):
                asyncio.current_task().cancel()
                await asyncio.sleep(0)
        async def check():
            async with live_database() as bundle:
                lease = await preparing(bundle)
                catalog, _ = adapters(bundle)
                drain = SqliteStageExecutionDrain(catalog._access)
                store = CancelledRelease(catalog._scopes, bundle[-1], catalog, stage_drain=drain)
                binding = StageBinding(stage_id="cancel-child", lease=lease, artifact=descriptor())
                allowed = await store.begin(StageBeginInput(binding=binding))
                with self.assertRaises(ArtifactLiveDrainError):
                    async with store.claim_stage(allowed.permit):
                        pass
                async with catalog._scopes.read_scope() as scope:
                    self.assertFalse(await drain.is_drained(scope, lease.operation_id))
        run_async(check())

    def test_repeated_parent_cancel_waits_for_one_release(self):
        async def check():
            entered, finish = asyncio.Event(), asyncio.Event()
            calls = []
            class BlockedRelease(SqliteStageAttemptStore):
                async def _release_acquired(self, acquisition):
                    calls.append(acquisition)
                    entered.set()
                    await finish.wait()
                    await super()._release_acquired(acquisition)
            async with live_database() as bundle:
                lease = await preparing(bundle)
                catalog, _ = adapters(bundle)
                drain = SqliteStageExecutionDrain(catalog._access)
                store = BlockedRelease(catalog._scopes, bundle[-1], catalog, stage_drain=drain)
                binding = StageBinding(stage_id="parent-cancel", lease=lease, artifact=descriptor())
                allowed = await store.begin(StageBeginInput(binding=binding))
                async def execute():
                    async with store.claim_stage(allowed.permit):
                        pass
                parent = asyncio.create_task(execute())
                await entered.wait()
                parent.cancel()
                await asyncio.sleep(0)
                parent.cancel()
                await asyncio.sleep(0)
                self.assertFalse(parent.done())
                finish.set()
                with self.assertRaises(asyncio.CancelledError):
                    await parent
                self.assertEqual(len(calls), 1)
                async with catalog._scopes.read_scope() as scope:
                    self.assertTrue(await drain.is_drained(scope, lease.operation_id))
        run_async(check())

    def test_unconsumed_orphan_binding_is_corruption_not_drained(self):
        async def check():
            async with live_database() as bundle:
                lease = await preparing(bundle)
                catalog, _ = adapters(bundle)
                ref = descriptor()
                async with bundle[1].transaction(lease.operation_id) as scope:
                    await catalog._access.insert(scope, StageBindingRow(lease.operation_id, "orphan", lease.world_uid,
                        lease.kind.value, lease.preparation_fingerprint, lease.fence, ref.kind.value,
                        str(ref.format_key), ref.format_version, ref.content_hash, ref.nbytes, ref.row_count))
                drain = SqliteStageExecutionDrain(catalog._access)
                async with catalog._scopes.read_scope() as scope:
                    with self.assertRaises(PublicationInfrastructureError):
                        await drain.is_drained(scope, lease.operation_id)
        run_async(check())

    def test_seal_completion_and_generation_correlation(self):
        async def check():
            async with live_database() as bundle:
                lease = await preparing(bundle)
                catalog, _ = adapters(bundle)
                scopes = catalog._scopes
                drain = SqliteStageExecutionDrain(scopes.access)
                store = SqliteStageAttemptStore(scopes, bundle[-1], catalog, stage_drain=drain)
                binding = StageBinding(stage_id="sealed-stage", lease=lease, artifact=descriptor())
                allowed = await store.begin(StageBeginInput(binding=binding))
                async with store.claim_stage(allowed.permit) as claim:
                    reservation = await catalog.reserve(lease, binding.artifact)
                    await writer_fact(bundle, reservation)
                    self.assertEqual(await store.seal_stage(claim, reservation), binding.artifact)
                    await writer_fact(bundle, reservation, release=True)
                confirmed = await store.recover(StageRecoveryInput(binding=binding, generation=1))
                self.assertEqual(confirmed.kind, "confirmed")
                wrong = await store.recover(StageRecoveryInput(binding=binding, generation=2))
                self.assertEqual(wrong.code.value, "STALE_STAGE_ATTEMPT")
        run_async(check())

    def test_consumed_drained_without_completion_cannot_retry(self):
        async def check():
            async with live_database() as bundle:
                lease = await preparing(bundle)
                catalog, _ = adapters(bundle)
                scopes = catalog._scopes
                drain = SqliteStageExecutionDrain(scopes.access)
                store = SqliteStageAttemptStore(scopes, bundle[-1], catalog, stage_drain=drain)
                binding = StageBinding(stage_id="stage-one", lease=lease, artifact=descriptor())
                allowed = await store.begin(StageBeginInput(binding=binding))
                async with store.claim_stage(allowed.permit):
                    async with scopes.read_scope() as scope:
                        self.assertFalse(await drain.is_drained(scope, lease.operation_id))
                async with scopes.read_scope() as scope:
                    self.assertTrue(await drain.is_drained(scope, lease.operation_id))
                outcome = await store.recover(StageRecoveryInput(binding=binding, generation=1))
                self.assertEqual(outcome.code.value, "INSUFFICIENT_EVIDENCE")
                with self.assertRaises(ArtifactStageAdmissionRejected) as caught:
                    async with store.claim_stage(allowed.permit):
                        self.fail("consumed generation dispatched twice")
                self.assertIs(caught.exception.error.code, StageAdmissionCode.GENERATION_STALE)
                mismatch = await store.recover(StageRecoveryInput(binding=binding, generation=2))
                self.assertEqual(mismatch.code.value, "STALE_STAGE_ATTEMPT")
        run_async(check())
