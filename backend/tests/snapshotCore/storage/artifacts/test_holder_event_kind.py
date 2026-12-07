"""Holder-only SQL enum boundary, runtime admission and event sequence."""
from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.artifacts.lifecycle.gc import ArtifactStorageEventKind
from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind as Kind
from app.db.mapper import from_row, to_row
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents as Events
from tests.snapshotCore.support.artifactFixtures import adapters, descriptor, preparing, close_preparation
from tests.snapshotCore.support.fixtures import live_database, run_async, unsafe_update


def template() -> ArtifactHolderEventRow:
    return ArtifactHolderEventRow("event", "artifact", "operation", "op", 1,
                                  None, None, None, None, 1, Kind.ACQUIRE)


class HolderEventKindTests(unittest.TestCase):
    def test_direct_construction_replace_and_sql_encoder_reject_wrong_types(self):
        row = template()
        for invalid in ("acquire", "unknown", None, True, ArtifactStorageEventKind.SEALED):
            with self.subTest(invalid=invalid):
                with self.assertRaises(TypeError):
                    replace(row, event_kind=invalid)
                forged = template()
                object.__setattr__(forged, "event_kind", invalid)
                if invalid is None:
                    # The shared mapper passes NULL through hooks; row/owner admission
                    # rejects it, and the existing SQL column is NOT NULL.
                    columns, values = to_row(forged)
                    self.assertIsNone(dict(zip(columns, values))["event_kind"])
                else:
                    with self.assertRaises(TypeError):
                        to_row(forged)
        columns, values = to_row(row)
        wire = dict(zip(columns, values))
        self.assertIs(type(wire["event_kind"]), str)
        for invalid in ("unknown", None, 1, Kind.ACQUIRE):
            with self.subTest(sql=invalid), self.assertRaises((TypeError, ValueError)):
                from_row(ArtifactHolderEventRow, {**wire, "event_kind": invalid})

    def test_forged_rows_and_wrong_append_status_keep_infrastructure_cause(self):
        async def check():
            for invalid in ("acquire", "unknown", None, ArtifactStorageEventKind.SEALED):
                row = template()
                object.__setattr__(row, "event_kind", invalid)
                access = SimpleNamespace(all_rows=AsyncMock(return_value=[row]), insert=AsyncMock())
                with self.subTest(invalid=invalid):
                    with self.assertRaises(PublicationInfrastructureError) as caught:
                        await Events.chain(access, None, "artifact")
                    self.assertIsInstance(caught.exception.__cause__, TypeError)
                    with self.assertRaises(PublicationInfrastructureError) as caught:
                        await Events.append(access, None, row, Kind.RELEASE)
                    self.assertIsInstance(caught.exception.__cause__, TypeError)
                    with self.assertRaises(PublicationInfrastructureError) as caught:
                        await Events.append(access, None, template(), invalid)
                    self.assertIsInstance(caught.exception.__cause__, TypeError)
                    access.insert.assert_not_awaited()
        run_async(check())

    def test_sqlite_roundtrip_both_statuses_sequence_and_idempotence(self):
        async def check():
            async with live_database() as bundle:
                catalog, _ = adapters(bundle)
                lease = await preparing(bundle)
                reservation = await catalog.reserve(lease, descriptor())
                await close_preparation(bundle, lease)
                access = catalog._access
                async with bundle[1].transaction(lease.operation_id) as scope:
                    row = (await Events.chain(access, scope, reservation.artifact_id))[0]
                    self.assertIs(row.event_kind, Kind.ACQUIRE)
                    for status in (Kind.ACQUIRE, Kind.RELEASE, Kind.RELEASE, Kind.ACQUIRE):
                        before = bundle[0].conn.total_changes
                        previous = (await Events.chain(access, scope, reservation.artifact_id))[0]
                        await Events.append(access, scope, row, status)
                        current = (await Events.chain(access, scope, reservation.artifact_id))[0]
                        self.assertIs(current.event_kind, status)
                        if previous.event_kind is status:
                            self.assertEqual(bundle[0].conn.total_changes, before)
                            self.assertEqual(current, previous)
                        else:
                            self.assertEqual(current.event_seq, previous.event_seq + 1)
                            self.assertEqual(current.predecessor_id, previous.event_id)
                    raw = await access.all(scope, "SELECT event_kind, typeof(event_kind) AS storage_type FROM artifact_holder_events WHERE artifact_id=? ORDER BY event_seq", (reservation.artifact_id,))
                    self.assertEqual([r["event_kind"] for r in raw], ["acquire", "release", "acquire"])
                    self.assertTrue(all(r["storage_type"] == "text" for r in raw))
        run_async(check())

    def test_unknown_persisted_status_refuses_with_decode_cause(self):
        async def check():
            async with live_database() as bundle:
                catalog, holders = adapters(bundle)
                lease = await preparing(bundle)
                ref = descriptor()
                reservation = await catalog.reserve(lease, ref)
                async with bundle[1].read_scope() as scope:
                    row = (await Events.chain(catalog._access, scope, reservation.artifact_id))[0]
                await unsafe_update(bundle[0], "artifact_holder_events", "event_id", row.event_id,
                                    "event_kind", "unknown")
                with self.assertRaises(PublicationInfrastructureError) as caught:
                    await holders.holders(ref)
                self.assertIsInstance(caught.exception.__cause__, ValueError)
                self.assertIn("unknown", str(caught.exception.__cause__))
        run_async(check())
