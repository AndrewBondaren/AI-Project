"""Artifact-bearing public port: real bytes, holders and publication transactions."""
import asyncio
import unittest
from copy import deepcopy
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest.mock import patch
from app.application.worldSnapshot.contracts.commitScope import CommitScope
from app.dataModel.identity.uid import EntityUid
from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError, UnknownCommitOutcome
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.dataModel.artifacts.lifecycle.holders import OperationHolder, SnapshotHolder
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode
from tests.snapshotCore.support.publicApply import HandlerMode
from tests.snapshotCore.support.artifactApply import compose_artifacts
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult
from tests.snapshotCore.support.artifactFixtures import descriptor
from tests.snapshotCore.storage.artifacts.test_staging import SqliteBlobFixture


class ArtifactApplyTests(unittest.TestCase):
    def test_cancel_cannot_release_live_publication_owner_after_verification(self):
        async def check(window):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, _, artifacts, lease = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                verify = artifacts.service.verify
                verified_event, resume_apply = asyncio.Event(), asyncio.Event()
                closed_event, resume_cancel = asyncio.Event(), asyncio.Event()
                async def pause_after_verify(ref, holder):
                    verified = await verify(ref, holder)
                    verified_event.set()
                    await resume_apply.wait()
                    return verified
                # The second window must pause outside the cancellation read scope,
                # so another task can claim the publication using the same connection.
                cancel = artifacts.leases._admission_store._transaction
                @asynccontextmanager
                async def pause_before_release(operation: EntityUid) -> AsyncGenerator[CommitScope, None]:
                    if closed_event.is_set():
                        await resume_cancel.wait()
                    async with cancel(operation) as scope:
                        yield scope
                    closed_event.set()
                with patch.object(artifacts.service, "verify", side_effect=pause_after_verify), \
                     patch.object(artifacts.leases._admission_store, "_transaction", side_effect=pause_before_release):
                    cancellation = None
                    if window == "before_release":
                        cancellation = asyncio.create_task(artifacts.service.cancel(lease.operation_id, lease.fence))
                        await asyncio.wait_for(closed_event.wait(), 5)
                    applying = asyncio.create_task(service.apply(request))
                    try:
                        await asyncio.wait_for(verified_event.wait(), 5)
                        if cancellation is None:
                            cancellation = asyncio.create_task(artifacts.service.cancel(lease.operation_id, lease.fence))
                        resume_cancel.set()
                        with self.assertRaises(OperationBusyError):
                            await cancellation
                        self.assertEqual(await artifacts.holders.holders(ref), (OperationHolder(lease=lease),))
                        self.assertEqual((await artifacts.service.collect("gc", (ref,))).retained, (ref,))
                    finally:
                        resume_cancel.set()
                        resume_apply.set()
                        result = await applying
                self.assertIs(result.category, Outcome.COMMITTED)
                self.assertEqual((await artifacts.service.cancel(lease.operation_id, lease.fence)).terminal, result)
        for window in ("before_close", "before_release"):
            with self.subTest(window=window):
                run_async(check(window))

    def test_missing_hold_and_unsupported_registry_refuse_before_handlers(self):
        async def check(mode):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handler, artifacts, lease = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                if mode == "missing_hold":
                    await artifacts.holders.release(ref, OperationHolder(lease=lease))
                    result = await service.apply(request)
                else:
                    with patch.object(artifacts.service, "_registry", ArtifactFormatRegistryBinding()):
                        result = await service.apply(request)
                self.assertIs(result.category, Outcome.REJECTED)
                self.assertIs(result.diagnostics[0].code, SnapshotApplyCode.ARTIFACT_UNAVAILABLE)
                self.assertEqual(handler.calls, [])
                self.assertEqual(await bundle[2].read("w1"), initial)
                stored = await bundle[5].read(request.operation_id)
                assert stored is not None
                self.assertEqual(stored.terminal, result)
        for mode in ("missing_hold", "unsupported"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_absent_artifact_is_typed_refusal(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                refs = (descriptor(), descriptor("another"))
                service, request, handler, _, _ = await compose_artifacts(bundle, initial, refs=refs)
                result = await service.apply(request)
                self.assertIs(result.category, Outcome.REJECTED)
                self.assertIs(result.diagnostics[0].code, SnapshotApplyCode.ARTIFACT_UNAVAILABLE)
                self.assertEqual(tuple(issue.artifact for issue in result.diagnostics), refs)
                self.assertEqual(handler.calls, [])
                self.assertEqual(await bundle[2].read("w1"), initial)
        run_async(check())

    def test_domain_refusals_and_cas_conflict_keep_original_hold(self):
        async def check(mode):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handler, artifacts, lease = await compose_artifacts(bundle, initial,
                    mode=HandlerMode.SUCCESS if mode == "cas_conflict" else HandlerMode(mode))
                ref = request.sections[0].patches[0].header.artifacts[0]
                compare = bundle[2].compare_append
                async def compare_or_conflict(scope, expected, target):
                    if mode == "cas_conflict":
                        expected = deepcopy(expected)
                        object.__setattr__(expected, "publication_id", "stale")
                    return await compare(scope, expected, target)
                with patch.object(bundle[2], "compare_append", side_effect=compare_or_conflict):
                    result = await service.apply(request)
                self.assertIs(result.category, Outcome.REJECTED if mode == "validate_refuse" else Outcome.CONFLICT)
                self.assertEqual(await bundle[2].read("w1"), initial)
                self.assertEqual(await artifacts.holders.holders(ref), (OperationHolder(lease=lease),))
                stored = await bundle[5].read(request.operation_id)
                assert stored is not None
                self.assertEqual(stored.terminal, result)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await bundle[2]._access.all(scope,
                        "SELECT operation_id FROM publication_operations WHERE operation_id LIKE 'effect-%'", ()), [])
                if mode == "validate_refuse":
                    self.assertEqual(handler.calls, ["validate"])
        for mode in ("validate_refuse", "apply_refuse", "cas_conflict"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_transfer_reuse_and_replay(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handler, artifacts, lease = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                self.assertEqual(await artifacts.holders.holders(ref), (OperationHolder(lease=lease),))
                with patch.object(artifacts.holders, "handoff", wraps=artifacts.holders.handoff) as transfer:
                    result = await service.apply(request)
                    self.assertEqual(transfer.call_args.args[3], (ref,))
                self.assertIs(result.category, Outcome.COMMITTED)
                holder = SnapshotHolder(snapshot=result.committed.world_snapshot)
                self.assertEqual(await artifacts.holders.holders(ref), (holder,))
                self.assertEqual((await artifacts.service.collect("gc", (ref,))).retained, (ref,))
                with patch.object(artifacts.service, "verify", side_effect=AssertionError("replay verify")), \
                     patch.object(bundle[2], "read", side_effect=AssertionError("replay target")):
                    self.assertEqual(await service.apply(request), result)
                next_service, next_request, _, next_artifacts, _ = await compose_artifacts(
                    bundle, result.committed.publication, operation="reuse", turn=2, refs=(ref,))
                with patch.object(next_artifacts.service, "verify", wraps=next_artifacts.service.verify) as verify:
                    next_result = await next_service.apply(next_request)
                    self.assertEqual(verify.call_args.args, (ref, holder))
                self.assertCountEqual(await artifacts.holders.holders(ref), (
                    holder, SnapshotHolder(snapshot=next_result.committed.world_snapshot)))
                self.assertEqual(handler.calls, ["validate", "apply"])
        run_async(check())

    def test_known_missing_and_corrupt_are_durable_refusals_before_target_reads(self):
        async def check(corrupt):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handler, artifacts, lease = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                path = artifacts.backend._path(ref)
                if corrupt:
                    path.write_bytes(b"broken")
                else:
                    path.unlink()
                rollback = bundle[1].driver.rollback
                rolled_back = []
                async def record_rollback(conn):
                    outcome = await rollback(conn)
                    rolled_back.append(True)
                    return outcome
                original = bundle[5].record_refusal
                async def record(claim, result):
                    self.assertTrue(rolled_back)
                    self.assertFalse(bundle[0].main_conn.in_transaction)
                    return await original(claim, result)
                with patch.object(bundle[1].driver, "rollback", side_effect=record_rollback), \
                     patch.object(bundle[5], "record_refusal", side_effect=record), \
                     patch.object(service._expected, "assign", side_effect=AssertionError("target read")):
                    result = await service.apply(request)
                self.assertIs(result.category, Outcome.REJECTED)
                self.assertIs(result.diagnostics[0].code, SnapshotApplyCode.ARTIFACT_UNAVAILABLE)
                self.assertEqual(handler.calls, [])
                self.assertEqual(await bundle[2].read("w1"), initial)
                self.assertEqual(await artifacts.holders.holders(ref), (OperationHolder(lease=lease),))
                stored = await bundle[5].read(request.operation_id)
                assert stored is not None
                self.assertEqual(stored.terminal, result)
        for corrupt in (False, True):
            with self.subTest(corrupt=corrupt):
                run_async(check(corrupt))

    def test_io_invariant_and_cancel_are_not_business_refusals(self):
        async def check(error):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handler, artifacts, lease = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                with patch.object(artifacts.backend, "verify", side_effect=error), \
                     patch.object(bundle[5], "record_refusal", wraps=bundle[5].record_refusal) as refuse:
                    with self.assertRaises(type(error)):
                        await service.apply(request)
                    refuse.assert_not_awaited()
                self.assertEqual(handler.calls, [])
                self.assertEqual(await bundle[2].read("w1"), initial)
                self.assertEqual(await artifacts.holders.holders(ref), (OperationHolder(lease=lease),))
                stored = await bundle[5].read(request.operation_id)
                assert stored is not None
                self.assertIsNone(stored.terminal)
        for error in (PermissionError("device"), ValueError("invariant"), asyncio.CancelledError()):
            with self.subTest(error=type(error).__name__):
                run_async(check(error))

    def test_rollback_after_handoff_preserves_operation_hold(self):
        async def check(error):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, _, artifacts, lease = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                with patch.object(bundle[2], "compare_append", side_effect=error):
                    with self.assertRaises(type(error)):
                        await service.apply(request)
                self.assertEqual(await bundle[2].read("w1"), initial)
                self.assertEqual(await artifacts.holders.holders(ref), (OperationHolder(lease=lease),))
                self.assertEqual((await artifacts.service.collect("gc", (ref,))).retained, (ref,))
                stored = await bundle[5].read(request.operation_id)
                assert stored is not None
                self.assertIsNone(stored.terminal)
        for error in (PublicationInfrastructureError("CAS IO"), asyncio.CancelledError()):
            with self.subTest(error=type(error).__name__):
                run_async(check(error))

    def test_unknown_commit_preserves_published_hold(self):
        async def check(mode):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handler, _, _ = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                commit = bundle[1].driver.commit
                async def lost_ack(conn):
                    cancelled = await commit(conn)
                    if "apply" in handler.calls:
                        if mode == "unknown":
                            raise OSError("commit acknowledgement lost")
                        return True
                    return cancelled
                with patch.object(bundle[1].driver, "commit", side_effect=lost_ack), \
                     patch.object(bundle[5], "record_refusal", wraps=bundle[5].record_refusal) as refuse:
                    with self.assertRaises(UnknownCommitOutcome if mode == "unknown" else asyncio.CancelledError):
                        await service.apply(request)
                    refuse.assert_not_awaited()
                async with live_database(bundle[0].path, seed=False) as fresh:
                    record = await fresh[5].read(request.operation_id)
                    assert record is not None
                    stored = record.terminal
                    assert isinstance(stored, SnapshotTestResult)
                    assert stored.committed is not None
                    artifacts = SqliteBlobFixture(fresh)
                    self.assertIs(stored.category, Outcome.COMMITTED)
                    self.assertEqual(await artifacts.holders.holders(ref), (
                        SnapshotHolder(snapshot=stored.committed.world_snapshot),))
                    self.assertEqual((await artifacts.service.collect("gc", (ref,))).retained, (ref,))
        for mode in ("unknown", "cancel"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_unknown_rollback_does_not_persist_refusal_or_release_holds(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handler, _, lease = await compose_artifacts(bundle, initial)
                ref = request.sections[0].patches[0].header.artifacts[0]
                rollback = bundle[1].driver.rollback
                async def lost_ack(conn):
                    cancelled = await rollback(conn)
                    if "apply" in handler.calls:
                        raise OSError("rollback acknowledgement lost")
                    return cancelled
                with patch.object(bundle[1].driver, "rollback", side_effect=lost_ack), \
                     patch.object(bundle[2], "compare_append", side_effect=PublicationInfrastructureError("CAS IO")), \
                     patch.object(bundle[5], "record_refusal", wraps=bundle[5].record_refusal) as refuse:
                    with self.assertRaises(UnknownCommitOutcome):
                        await service.apply(request)
                    refuse.assert_not_awaited()
                async with live_database(bundle[0].path, seed=False) as fresh:
                    stored = await fresh[5].read(request.operation_id)
                    assert stored is not None
                    self.assertIsNone(stored.terminal)
                    self.assertEqual(await fresh[2].read("w1"), initial)
                    artifacts = SqliteBlobFixture(fresh)
                    self.assertEqual(await artifacts.holders.holders(ref), (OperationHolder(lease=lease),))
                    with self.assertRaises(OperationBusyError):
                        await artifacts.service.cancel(lease.operation_id, lease.fence)
                    self.assertEqual((await artifacts.service.collect("gc", (ref,))).retained, (ref,))
        run_async(check())
