"""Exact staged-attempt membership uses the caller's real SQLite transaction."""

import asyncio
import sqlite3
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.application.artifacts.lifecycle.leaseErrors import ArtifactLeaseRefused
from app.application.publication.errors import PublicationInfrastructureError, UnknownCommitOutcome
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationOwner
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.db.models.artifacts.leaseRows import ArtifactLeaseEventRow
from app.db.models.snapshotCore.operationRows import PublicationOperationEventRow
from tests.snapshotCore.support.artifactFixtures import adapters, close_preparation, descriptor, preparing, sealed
from tests.snapshotCore.support.fixtures import live_database, run_async, unsafe_update


class ScopedHeldTests(unittest.TestCase):
    async def claim(self, bundle, lease):
        await close_preparation(bundle, lease, ready=True)
        owner = await bundle[-1].claim_publication(lease.kind, lease.operation_id, lease.world_uid,
                                                 lease.preparation_fingerprint, "b" * 64)
        self.assertIsInstance(owner, PublicationOwner)
        return owner

    def test_exact_membership_order_no_writes_drain_or_seal_and_empty(self):
        async def check():
            async with live_database() as bundle:
                catalog, holders = adapters(bundle)
                lease = await preparing(bundle)
                refs = tuple(descriptor(name) for name in ("z", "a", "b"))
                for ref in refs:
                    await sealed(bundle, catalog, lease, ref)
                await self.claim(bundle, lease)
                async with bundle[1].transaction(lease.operation_id) as scope:
                    with patch.object(holders._access, "insert", side_effect=AssertionError("write")), \
                            patch.object(holders._stage_drain, "assert_drained", side_effect=AssertionError("drain")), \
                            patch.object(holders._catalog, "is_sealed", side_effect=AssertionError("seal")):
                        result = await holders.read_operation_held(scope, lease)
                        self.assertEqual(result, tuple(sorted(refs, key=lambda ref: ref.content_hash)))
                empty = await preparing(bundle, "empty")
                await self.claim(bundle, empty)
                async with bundle[1].transaction(empty.operation_id) as scope:
                    self.assertEqual(await holders.read_operation_held(scope, empty), ())
        run_async(check())

    def test_admission_scope_and_exact_lease_failures_are_not_empty(self):
        async def check():
            async with live_database() as bundle, live_database() as foreign:
                _, holders = adapters(bundle)
                lease = await preparing(bundle)
                async with bundle[1].transaction(lease.operation_id) as scope:
                    with self.assertRaises(PublicationInfrastructureError) as caught:
                        await holders.read_operation_held(scope, lease)
                    self.assertIsInstance(caught.exception.__cause__, ArtifactLeaseRefused)
                await close_preparation(bundle, lease, ready=True)
                async with bundle[1].transaction(lease.operation_id) as scope:
                    with self.assertRaisesRegex(PublicationInfrastructureError, "claimed publication"):
                        await holders.read_operation_held(scope, lease)
                await bundle[-1].claim_publication(lease.kind, lease.operation_id, lease.world_uid,
                                                  lease.preparation_fingerprint, "b" * 64)
                async with bundle[1].transaction(lease.operation_id) as scope:
                    for values in ({"fence": 2}, {"world_uid": "other"}):
                        bad = OperationLeaseRef(**(lease.model_dump() | values))
                        with self.assertRaises(PublicationInfrastructureError) as caught:
                            await holders.read_operation_held(scope, bad)
                        self.assertIsInstance(caught.exception.__cause__, ArtifactLeaseRefused)
                    with self.assertRaises(PublicationInfrastructureError):
                        await asyncio.create_task(holders.read_operation_held(scope, lease))
                    with self.assertRaises(PublicationInfrastructureError):
                        await holders.read_operation_held(scope.read_scope, lease)
                with self.assertRaises(PublicationInfrastructureError):
                    await holders.read_operation_held(scope, lease)
                async with bundle[1].transaction("other") as scope:
                    with self.assertRaisesRegex(PublicationInfrastructureError, "operation mismatch"):
                        await holders.read_operation_held(scope, lease)
                async with foreign[1].transaction(lease.operation_id) as scope:
                    with self.assertRaises(PublicationInfrastructureError):
                        await holders.read_operation_held(scope, lease)
                direct = await bundle[-1].claim_publication(OperationKind.SNAPSHOT_APPLY, "direct", "w1", "a" * 64, "b" * 64)
                async with bundle[1].transaction("direct") as scope:
                    with self.assertRaises(PublicationInfrastructureError) as caught:
                        await holders.read_operation_held(scope, direct.lease)
                    self.assertIsInstance(caught.exception.__cause__, ArtifactLeaseRefused)
        run_async(check())

    def test_sql_fault_unknown_and_cancellation_preserve_categories(self):
        async def check():
            async with live_database() as bundle:
                _, holders = adapters(bundle)
                lease = await preparing(bundle)
                await self.claim(bundle, lease)
                async with bundle[1].transaction(lease.operation_id) as scope:
                    fault = sqlite3.OperationalError("read failed")
                    with patch.object(holders._catalog, "_lease", side_effect=fault):
                        with self.assertRaises(PublicationInfrastructureError) as caught:
                            await holders.read_operation_held(scope, lease)
                        self.assertIs(caught.exception.__cause__, fault)
                    for fault in (UnknownCommitOutcome("unknown"), asyncio.CancelledError()):
                        with patch.object(holders._catalog, "_lease", side_effect=fault):
                            with self.assertRaises(type(fault)) as caught:
                                await holders.read_operation_held(scope, lease)
                            self.assertIs(caught.exception, fault)
                    with self.assertRaises(ValidationError):
                        await holders.read_operation_held(scope, None)
        run_async(check())

    def test_corrupt_chain_and_orphan_are_not_hidden_by_inventory(self):
        async def check(mode):
            async with live_database() as bundle:
                catalog, holders = adapters(bundle)
                lease = await preparing(bundle)
                reservation = await sealed(bundle, catalog, lease, descriptor())
                await self.claim(bundle, lease)
                if mode == "chain":
                    await unsafe_update(bundle[0], "artifact_holder_events", "artifact_id",
                                        reservation.artifact_id, "event_seq", 3)
                else:
                    await unsafe_update(bundle[0], "artifact_holder_events", "artifact_id",
                                        reservation.artifact_id, "artifact_id", "missing")
                async with bundle[1].transaction(lease.operation_id) as scope:
                    with self.assertRaises(PublicationInfrastructureError):
                        await holders.read_operation_held(scope, lease)
        for mode in ("chain", "orphan"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_historical_fence_membership_and_future_fence_fault(self):
        async def check():
            async with live_database() as bundle:
                catalog, holders = adapters(bundle)
                lease = await preparing(bundle)
                old, current = descriptor("old"), descriptor("current")
                old_reservation = await sealed(bundle, catalog, lease, old)
                current_reservation = await sealed(bundle, catalog, lease, current)
                await self.claim(bundle, lease)
                # Defensive persisted-state fixture, not a production resume API.
                async with bundle[1].transaction(lease.operation_id) as scope:
                    previous = await bundle[-1]._event(lease.operation_id, scope)
                    await holders._access.insert(scope, PublicationOperationEventRow("resume-ready", lease.operation_id,
                        previous.event_id, previous.event_seq + 1, "ready", 2))
                    await holders._access.insert(scope, ArtifactLeaseEventRow("resume-closed", lease.operation_id,
                        lease.operation_id + "-closed", 3, 2, False))
                owner = await bundle[-1].claim_publication(lease.kind, lease.operation_id, lease.world_uid,
                                                          lease.preparation_fingerprint, "b" * 64)
                await unsafe_update(bundle[0], "artifact_holder_events", "artifact_id",
                                    current_reservation.artifact_id, "fence", 2)
                async with bundle[1].transaction(lease.operation_id) as scope:
                    self.assertEqual(await holders.read_operation_held(scope, owner.lease), (current,))
                    self.assertCountEqual(await bundle[-1]._artifacts.read(scope.read_scope, lease.operation_id),
                                          (old, current))
                    with self.assertRaises(PublicationInfrastructureError):
                        await holders.read_operation_held(scope, lease)
                await unsafe_update(bundle[0], "artifact_holder_events", "artifact_id",
                                    old_reservation.artifact_id, "fence", 3)
                async with bundle[1].transaction(lease.operation_id) as scope:
                    with self.assertRaises(PublicationInfrastructureError):
                        await holders.read_operation_held(scope, owner.lease)
        run_async(check())
