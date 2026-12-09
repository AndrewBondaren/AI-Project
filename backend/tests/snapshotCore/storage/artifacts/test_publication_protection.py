"""Real SQLite protection, physical verification and publication lifetime."""
import asyncio
import unittest
from unittest.mock import patch

from app.application.artifacts.lifecycle.leaseErrors import ArtifactLeaseRefused
from app.application.artifacts.verificationErrors import ArtifactContentUnavailable, ArtifactVerificationUnavailable
from app.application.publication.errors import OperationBusyError, PublicationInfrastructureError, UnknownCommitOutcome
from app.dataModel.artifacts.lifecycle.holders import ArtifactRetentionHolder, OperationHolder, PinHolder, SnapshotHolder
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.leaseFailure import ArtifactLeaseFailureCode
from app.dataModel.artifacts.verification import ArtifactVerificationCode
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents
from tests.snapshotCore.storage.artifacts.test_staging import SqliteBlobFixture
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async, unsafe_update
from tests.snapshotCore.support.artifactFixtures import snapshot_metadata


async def prepared(fixture, bundle, name):
    lease = await fixture.open(name)
    await fixture.service.finish_preparation(lease, ())
    await bundle[-1].claim_publication(lease.kind, lease.operation_id, lease.world_uid,
                                      lease.preparation_fingerprint, "b" * 64)
    return lease


async def retained(fixture):
    source = await fixture.open("source")
    ref = await fixture.stager.stage(source, b"payload")
    owner = await fixture.stager.stage(source, b"owner")
    retention = ArtifactRetentionHolder(artifact=owner)
    await fixture.holders.acquire(ref, retention)
    await fixture.service.finish_preparation(source, (ref, owner))
    await fixture.holders.release(ref, OperationHolder(lease=source))
    return ref, retention


async def pin_fixture(bundle, fixture, ref):
    """Persist the FK owner; this fixture does not claim Pack authorization."""
    async with bundle[1].transaction("pin-fixture") as scope:
        publication = await bundle[2].initialize(scope, "w1")
        artifact = await fixture.catalog._find(scope, ref)
        await fixture.catalog._access.one(scope, """INSERT INTO pack_execution_pins
            (pin_id,store_id,execution_id,invocation_id,logical_read_key,world_uid,publication_id,manifest_artifact_id)
            VALUES (?,?,?,?,?,?,?,?) RETURNING pin_id""",
            ("pin", "test-store", "test-execution", "test-invocation", "test-read", "w1", publication.publication_id, artifact.artifact_id))
    holder = PinHolder(pin_id="pin")
    await fixture.holders.acquire(ref, holder)
    return holder


class PublicationProtectionTests(unittest.TestCase):
    def test_snapshot_protection_does_not_acquire_operation_hold(self):
        async def check():
            async with live_database() as bundle:
                await live_started(bundle)
                f = SqliteBlobFixture(bundle)
                source = await f.service.open_operation("source", "w1", OperationKind.SNAPSHOT_APPLY, "a" * 64)
                ref = await f.stager.stage(source, b"published")
                await f.service.finish_preparation(source, (ref,))
                await bundle[-1].claim_publication(source.kind, source.operation_id, source.world_uid,
                                                  source.preparation_fingerprint, "b" * 64)
                async with bundle[1].transaction(source.operation_id) as scope:
                    snapshots = await snapshot_metadata(bundle, scope, source, (ref,))
                    await f.holders.handoff(scope, source, snapshots, (ref,))
                lease = await prepared(f, bundle, "publication")
                with patch.object(SqliteArtifactHolderEvents, "_append_validated", wraps=SqliteArtifactHolderEvents._append_validated) as append:
                    verified = await f.service.verify_for_publication(ref, lease)
                    append.assert_not_awaited()
                self.assertEqual(verified.holder, SnapshotHolder(snapshot=snapshots[0]))
                self.assertEqual(await f.holders.holders(ref), (verified.holder,))
        run_async(check())

    def test_release_waits_for_guard_and_cannot_remove_committed_protection(self):
        async def check():
            async with live_database() as first, live_database(first[0].path, seed=False) as second:
                a, b = SqliteBlobFixture(first), SqliteBlobFixture(second)
                ref, retention = await retained(a)
                lease = await prepared(a, first, "publication")
                entered, resume, release_started = asyncio.Event(), asyncio.Event(), asyncio.Event()
                physical = a.backend.verify
                async def blocked(candidate):
                    entered.set()
                    await resume.wait()
                    await physical(candidate)
                async def release():
                    release_started.set()
                    await b.holders.release(ref, OperationHolder(lease=lease))
                with patch.object(a.backend, "verify", side_effect=blocked):
                    task = asyncio.create_task(a.service.verify_for_publication(ref, lease))
                    await entered.wait()
                    releasing = asyncio.create_task(release())
                    await release_started.wait()
                    self.assertFalse(releasing.done())
                    resume.set()
                    await task
                    with self.assertRaises(OperationBusyError):
                        await releasing
                await b.holders.release(ref, retention)
                self.assertEqual((await b.service.collect("gc", (ref,))).retained, (ref,))
                self.assertTrue(a.backend._path(ref).exists())
        run_async(check())

    def test_source_release_before_protection_prevents_acquire(self):
        async def check():
            async with live_database() as bundle:
                f = SqliteBlobFixture(bundle)
                ref, retention = await retained(f)
                lease = await prepared(f, bundle, "publication")
                await f.holders.release(ref, retention)
                with patch.object(f.backend, "verify", wraps=f.backend.verify) as verify:
                    with self.assertRaises(ArtifactVerificationUnavailable) as caught:
                        await f.service.verify_for_publication(ref, lease)
                    self.assertIs(caught.exception.failure.code, ArtifactVerificationCode.NOT_HELD)
                    verify.assert_not_awaited()
                self.assertEqual(await f.holders.holders(ref), ())
        run_async(check())

    def test_commit_cancel_and_unknown_exit_do_not_report_success_or_release(self):
        async def check(mode):
            async with live_database() as first, live_database(first[0].path, seed=False) as second:
                a, b = SqliteBlobFixture(first), SqliteBlobFixture(second)
                ref, retention = await retained(a)
                lease = await prepared(a, first, "publication")
                command = "rollback" if mode == "rollback" else "commit"
                settle = getattr(first[1].driver, command)
                async def interrupted(conn):
                    await settle(conn)
                    if mode == "cancel":
                        return True
                    raise OSError("ack lost")
                with patch.object(first[1].driver, command, side_effect=interrupted):
                    if mode == "rollback":
                        with patch.object(a.backend, "verify", side_effect=ArtifactContentUnavailable(ref, ArtifactVerificationCode.MISSING_CONTENT)):
                            with self.assertRaises(UnknownCommitOutcome):
                                await a.service.verify_for_publication(ref, lease)
                    else:
                        expected = asyncio.CancelledError if mode == "cancel" else UnknownCommitOutcome
                        with self.assertRaises(expected):
                            await a.service.verify_for_publication(ref, lease)
                held = await b.holders.holders(ref)
                self.assertIn(retention, held)
                self.assertEqual(OperationHolder(lease=lease) in held, mode != "rollback")
        for mode in ("commit", "rollback", "cancel"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_retention_acquires_once_and_reuses_admission_catalog_and_chain(self):
        async def check():
            async with live_database() as bundle:
                f = SqliteBlobFixture(bundle)
                ref, retention = await retained(f)
                lease = await prepared(f, bundle, "publication")
                catalog = f.holders._catalog
                with patch.object(bundle[-1], "_load", wraps=bundle[-1]._load) as load, \
                     patch.object(catalog, "_find", wraps=catalog._find) as find, \
                     patch.object(SqliteArtifactHolderEvents, "chain", wraps=SqliteArtifactHolderEvents.chain) as chain, \
                     patch.object(f.backend, "verify", wraps=f.backend.verify) as verify, \
                     patch.object(f.backend, "_verify", wraps=f.backend._verify) as physical, \
                     patch.object(bundle[1].driver, "begin", wraps=bundle[1].driver.begin) as begin, \
                     patch.object(bundle[1].driver, "commit", wraps=bundle[1].driver.commit) as commit:
                    result = await f.service.verify_for_publication(ref, lease)
                self.assertEqual(result.holder, OperationHolder(lease=lease))
                self.assertEqual(result.ref, ref)
                self.assertEqual(sum(call.args[0] == lease.operation_id for call in load.call_args_list), 1)
                self.assertEqual(find.await_count, 1)
                self.assertEqual(chain.await_count, 1)
                self.assertEqual(verify.await_count, 1)
                self.assertEqual(physical.call_count, 1)
                self.assertEqual(begin.await_count, 1)
                self.assertEqual(commit.await_count, 1)
                self.assertEqual(set(await f.holders.holders(ref)), {retention, result.holder})
                with patch.object(SqliteArtifactHolderEvents, "_append_validated", wraps=SqliteArtifactHolderEvents._append_validated) as append:
                    await f.service.verify_for_publication(ref, lease)
                    append.assert_not_awaited()
                with self.assertRaises(OperationBusyError):
                    await f.holders.release(ref, result.holder)
                with self.assertRaises(OperationBusyError):
                    await f.service.cancel(lease.operation_id, lease.fence)
        run_async(check())

    def test_released_owner_future_fence_is_checked_before_live_filter(self):
        async def check():
            async with live_database() as bundle:
                f = SqliteBlobFixture(bundle)
                ref, _ = await retained(f)
                lease = await prepared(f, bundle, "publication")
                await unsafe_update(bundle[0], "artifact_holder_events", "operation_id", "source", "fence", 2)
                with patch.object(f.backend, "verify", wraps=f.backend.verify) as verify:
                    with self.assertRaises(PublicationInfrastructureError):
                        await f.service.verify_for_publication(ref, lease)
                    verify.assert_not_awaited()
        run_async(check())

    def test_pin_and_foreign_operation_remain_after_current_acquire(self):
        async def check():
            for pin_only in (False, True):
                async with live_database() as bundle:
                    f = SqliteBlobFixture(bundle)
                    source = await f.open("source")
                    ref = await f.stager.stage(source, b"payload")
                    await f.service.finish_preparation(source, (ref,))
                    original = OperationHolder(lease=source)
                    if pin_only:
                        original = await pin_fixture(bundle, f, ref)
                        await f.holders.release(ref, OperationHolder(lease=source))
                    lease = await prepared(f, bundle, "publication")
                    result = await f.service.verify_for_publication(ref, lease)
                    self.assertEqual(set(await f.holders.holders(ref)), {original, result.holder})
        run_async(check())

    def test_failed_verification_rolls_back_acquire_and_preserves_failure(self):
        async def check():
            async with live_database() as bundle:
                f = SqliteBlobFixture(bundle)
                ref, retention = await retained(f)
                lease = await prepared(f, bundle, "publication")
                failures = (ArtifactContentUnavailable(ref, ArtifactVerificationCode.MISSING_CONTENT),
                            OSError("storage failure"), asyncio.CancelledError())
                for failure in failures:
                    with patch.object(f.backend, "verify", side_effect=failure):
                        expected = ArtifactVerificationUnavailable if isinstance(failure, ArtifactContentUnavailable) else type(failure)
                        with self.assertRaises(expected) as caught:
                            await f.service.verify_for_publication(ref, lease)
                    if isinstance(failure, ArtifactContentUnavailable):
                        self.assertIs(caught.exception.__cause__, failure)
                        self.assertEqual(caught.exception.failure.holder, OperationHolder(lease=lease))
                    else:
                        self.assertIs(caught.exception, failure)
                    self.assertEqual(await f.holders.holders(ref), (retention,))
        run_async(check())

    def test_partial_batch_keeps_first_committed_hold(self):
        async def check():
            async with live_database() as bundle:
                f = SqliteBlobFixture(bundle)
                ref, retention = await retained(f)
                lease = await prepared(f, bundle, "publication")
                await f.service.verify_for_publication(ref, lease)
                with patch.object(f.backend, "verify", side_effect=OSError("later failure")):
                    with self.assertRaises(OSError):
                        await f.service.verify_for_publication(retention.artifact, lease)
                self.assertIn(OperationHolder(lease=lease), await f.holders.holders(ref))
                self.assertNotIn(OperationHolder(lease=lease), await f.holders.holders(retention.artifact))
        run_async(check())

    def test_phase_and_clean_admission_refuse_before_physical_io(self):
        async def check():
            async with live_database() as bundle:
                f = SqliteBlobFixture(bundle)
                ref, _ = await retained(f)
                lease = await f.open("publication")
                with patch.object(f.backend, "verify", wraps=f.backend.verify) as verify:
                    with self.assertRaises(ArtifactLeaseRefused) as caught:
                        await f.service.verify_for_publication(ref, lease)
                    self.assertIs(caught.exception.failure.code, ArtifactLeaseFailureCode.ADMISSION_OPEN)
                    await f.service.finish_preparation(lease, ())
                    with self.assertRaises(PublicationInfrastructureError):
                        await f.service.verify_for_publication(ref, lease)
                    stale = OperationLeaseRef(operation_id=lease.operation_id, world_uid=lease.world_uid,
                        kind=lease.kind, preparation_fingerprint=lease.preparation_fingerprint, fence=2)
                    with self.assertRaises(ArtifactLeaseRefused) as caught:
                        await f.service.verify_for_publication(ref, stale)
                    self.assertIs(caught.exception.failure.code, ArtifactLeaseFailureCode.FENCE_MISMATCH)
                    verify.assert_not_awaited()
        run_async(check())

    def test_foreign_valid_graph_rejected_before_io(self):
        async def check():
            async with live_database() as first, live_database() as second:
                a, b = SqliteBlobFixture(first), SqliteBlobFixture(second)
                a.holders.assert_publication_binding(a.catalog, a.leases)
                with self.assertRaises(PublicationInfrastructureError):
                    a.holders.assert_publication_binding(b.catalog, b.leases)
                with self.assertRaises(PublicationInfrastructureError):
                    a.holders.assert_publication_binding(a.catalog, b.leases)
        run_async(check())
