"""New operation transitions against persisted current/historical stage claims."""
from contextlib import AsyncExitStack, asynccontextmanager
import unittest
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents
from unittest.mock import patch

from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError, UnknownCommitOutcome
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationOwner, PublicationTerminal
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.staging.stageAttempt import StageBinding, StageBeginInput
from app.dataModel.worldSnapshot.results.publication import PackActivationResult, PackActivationDisposition
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.db.models.artifacts.stageAttemptRows import StageGenerationRow
from app.db.models.artifacts.leaseRows import ArtifactWriterClaimRow
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow
from app.db.repositories.sqlite.artifacts.holderStore import SqliteArtifactHolders
from app.db.models.snapshotCore.operationRows import PublicationOperationEventRow, PublicationRequestRow
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from tests.snapshotCore.support.artifactFixtures import adapters, descriptor, snapshot_metadata
from tests.snapshotCore.support.diagnostics import target_issue
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async, unsafe_update
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult


@asynccontextmanager
async def persisted_claim(consumer, blocker, fence):
    async with live_database() as bundle, AsyncExitStack() as claims:
        db, commits, world, _, _, operations = bundle
        catalog, holders = adapters(bundle)
        drain = SqliteStageExecutionDrain(catalog._scopes.access)
        leases = SqliteArtifactLeases(catalog._scopes, operations, operations._artifacts, stage_drain=drain)
        async with commits.transaction("bootstrap") as scope:
            root = await world.initialize(scope, "w1")
        if consumer == "handoff":
            await live_started(bundle)
        kind = OperationKind.SNAPSHOT_APPLY if consumer == "handoff" else OperationKind.PACK_ACTIVATION
        lease = await leases.open_operation("guard", "w1", kind, "a" * 64)
        ref = descriptor()
        reservation = await catalog.reserve(lease, ref)
        if consumer == "handoff":
            async with leases.writer(reservation):
                await catalog.seal(reservation)
        if blocker == "full":
            store = SqliteStageAttemptStore(catalog._scopes, operations, catalog, stage_drain=drain)
            allowed = await store.begin(StageBeginInput(binding=StageBinding(stage_id="stage", lease=lease, artifact=ref)))
            await claims.enter_async_context(store.claim_stage(allowed.permit))
        else:
            await claims.enter_async_context(leases.writer(reservation))

        # Simulate a persisted legacy transition with an outstanding claim. The
        # claim itself is lawfully acquired. Restore the exact DDL guard before
        # testing runtime consumers; no authority reader/predicate is replaced.
        async with db.conn.execute("SELECT sql FROM sqlite_master WHERE type='trigger' AND name='publication_operation_events_transition'") as cursor:
            trigger = (await cursor.fetchone())[0]
        await db.conn.execute("DROP TRIGGER publication_operation_events_transition")
        try:
            async with commits.transaction(lease.operation_id) as scope:
                await leases._admission_store._close(scope, lease)
                phases = [("ready", 1)]
                if fence == 2:
                    phases += [("applying", 1), ("recovery_required", 1), ("ready", 2)]
                if consumer != "claim":
                    phases += [("applying", fence)]
                if fence == 2 or consumer != "claim":
                    await catalog._access.insert(scope, PublicationRequestRow(lease.operation_id, "b" * 64))
                for phase, current in phases:
                    previous = await operations._event(lease.operation_id, scope)
                    await catalog._access.insert(scope, PublicationOperationEventRow(
                        f"event-{previous.event_seq + 1}", lease.operation_id, previous.event_id,
                        previous.event_seq + 1, phase, current))
        finally:
            await db.conn.execute(trigger)
        owner = PublicationOwner(lease=lease.model_copy(update={"fence": fence}))
        refusal = SnapshotTestResult(category=SnapshotApplyOutcomeKind.REJECTED, operation_id=lease.operation_id,
            request_fingerprint="b" * 64, committed=None, diagnostics=(target_issue("refused"),))
        terminal = PackActivationResult(operation_id=lease.operation_id, request_fingerprint="b" * 64,
            manifest=ref, disposition=PackActivationDisposition.READY_INACTIVE, publication=root)

        async def invoke():
            if consumer == "claim":
                return await operations.claim_publication(lease.kind, lease.operation_id, lease.world_uid,
                    lease.preparation_fingerprint, "b" * 64)
            if consumer == "refusal":
                return await operations.record_refusal(owner, refusal)
            async with commits.transaction(lease.operation_id) as scope:
                return await operations.record_terminal(scope, terminal)

        yield bundle, catalog, holders, lease, invoke, claims.aclose


class TransitionDrainTests(unittest.TestCase):
    def test_handoff_full_guard_refusal_survives_caller_commit_without_mutations(self):
        async def check():
            for fault in (None, UnknownCommitOutcome, PublicationInfrastructureError):
                with self.subTest(fault=fault):
                    async with persisted_claim("handoff", "full", 1) as (bundle, catalog, holders, lease, invoke, release):
                        if fault is not None:
                            await release()
                        access = catalog._access
                        sql = "SELECT * FROM artifact_holder_events ORDER BY event_id"
                        async with bundle[1].read_scope() as read_scope:
                            before = await access.all_rows(read_scope, ArtifactHolderEventRow, sql)
                        original_read = access.all_rows
                        failure = None if fault is None else fault("handoff authority read failed")

                        async def read(scope, model, *args, **kwargs):
                            if model is StageGenerationRow and failure is not None:
                                raise failure
                            return await original_read(scope, model, *args, **kwargs)

                        async with bundle[1].transaction(lease.operation_id) as scope:
                            snapshots = await snapshot_metadata(bundle, scope, lease, (descriptor(),))
                            changes = bundle[0].conn.total_changes
                            with patch.object(access, "all_rows", read), \
                                 patch.object(SqliteArtifactHolderEvents, "append", wraps=SqliteArtifactHolderEvents.append) as append:
                                with self.assertRaises(OperationBusyError if fault is None else fault) as caught:
                                    await holders.handoff(scope, lease, snapshots, (descriptor(),))
                                if failure is not None:
                                    self.assertIs(caught.exception, failure)
                                append.assert_not_called()
                            scope.assert_active()
                            self.assertEqual(bundle[0].conn.total_changes, changes)
                            self.assertEqual(await access.all_rows(scope, ArtifactHolderEventRow, sql), before)
                            # Refusal was caught; normal exit commits the outer UOW.
                        self.assertIsNotNone(await bundle[4].read(snapshots[0]))
                        async with bundle[1].read_scope() as read_scope:
                            self.assertEqual(await access.all_rows(read_scope, ArtifactHolderEventRow, sql), before)
                        self.assertIsNone((await bundle[-1].read(lease.operation_id)).terminal)
        run_async(check())

    def test_current_and_historical_claims_block_before_any_mutation(self):
        async def check():
            for consumer in ("claim", "terminal", "refusal"):
                for blocker in ("full", "local"):
                    for fence in (1, 2):
                        with self.subTest(consumer=consumer, blocker=blocker, fence=fence):
                            async with persisted_claim(consumer, blocker, fence) as (bundle, catalog, holders, lease, invoke, release):
                                before = await bundle[-1].read(lease.operation_id)
                                held = await holders.holders(descriptor())
                                changes = bundle[0].conn.total_changes
                                with self.assertRaises(OperationBusyError):
                                    await invoke()
                                self.assertEqual(bundle[0].conn.total_changes, changes)
                                self.assertEqual(await bundle[-1].read(lease.operation_id), before)
                                self.assertEqual(await holders.holders(descriptor()), held)
        run_async(check())

    def test_unknown_sql_predicate_preserves_error_and_has_no_effects(self):
        async def check():
            for consumer in ("claim", "terminal", "refusal"):
                for blocker, model in (("full", StageGenerationRow), ("local", ArtifactWriterClaimRow)):
                    with self.subTest(consumer=consumer, blocker=blocker):
                        async with persisted_claim(consumer, blocker, 2) as (bundle, catalog, holders, lease, invoke, release):
                            before = await bundle[-1].read(lease.operation_id)
                            changes = bundle[0].conn.total_changes
                            read = catalog._access.all_rows
                            unknown = UnknownCommitOutcome("injected authoritative SQL read failure")
                            async def fail_read(scope, row_model, *args, **kwargs):
                                if row_model is model:
                                    raise unknown
                                return await read(scope, row_model, *args, **kwargs)
                            with patch.object(catalog._access, "all_rows", fail_read):
                                with self.assertRaises(UnknownCommitOutcome) as caught:
                                    await invoke()
                            self.assertIs(caught.exception, unknown)
                            self.assertEqual(bundle[0].conn.total_changes, changes)
                            self.assertEqual(await bundle[-1].read(lease.operation_id), before)
        run_async(check())

    def test_corrupt_predicate_is_infrastructure_not_busy(self):
        async def check():
            for consumer in ("claim", "terminal", "refusal"):
                for blocker in ("full", "local"):
                    with self.subTest(consumer=consumer, blocker=blocker):
                        async with persisted_claim(consumer, blocker, 2) as (bundle, catalog, holders, lease, invoke, release):
                            if blocker == "full":
                                target = ("artifact_stage_generations", "stage_id", "stage", "predecessor_generation", 7)
                            else:
                                async with bundle[1].read_scope() as scope:
                                    row = (await bundle[-1].writer_claims.read_active(scope, lease.operation_id))[0]
                                target = ("artifact_writer_claims", "event_id", row.event_id, "event_seq", 7)
                            old = await unsafe_update(bundle[0], *target)
                            before = await bundle[-1].read(lease.operation_id)
                            changes = bundle[0].conn.total_changes
                            try:
                                with self.assertRaises(PublicationInfrastructureError):
                                    await invoke()
                                self.assertEqual(bundle[0].conn.total_changes, changes)
                                self.assertEqual(await bundle[-1].read(lease.operation_id), before)
                            finally:
                                await unsafe_update(bundle[0], *target[:-1], old)
        run_async(check())

    def test_exact_terminal_and_refusal_replay_skip_new_drain(self):
        async def check():
            for consumer in ("terminal", "refusal"):
                with self.subTest(consumer=consumer):
                    async with persisted_claim(consumer, "full", 1) as (bundle, catalog, holders, lease, invoke, release):
                        # A replay must not consult current stage state. First
                        # commit the result after a real full claim release.
                        await release()
                        await invoke()
                        before = await bundle[-1].read(lease.operation_id)
                        changes = bundle[0].conn.total_changes
                        with patch.object(catalog._access, "all_rows", wraps=catalog._access.all_rows) as reads:
                            await invoke()
                            replay = await bundle[-1].claim_publication(lease.kind, lease.operation_id, lease.world_uid,
                                lease.preparation_fingerprint, "b" * 64)
                            self.assertIsInstance(replay, PublicationTerminal)
                            self.assertEqual(replay.record, before)
                            self.assertFalse(any(call.args[1] in (StageGenerationRow, ArtifactWriterClaimRow)
                                                 for call in reads.await_args_list))
                        self.assertEqual(bundle[0].conn.total_changes, changes)
        run_async(check())
