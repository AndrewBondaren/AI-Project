"""Typed row admission at the existing mapper; format support remains owning policy."""

import unittest

from pydantic import ValidationError

from app.application.publication.errors import PublicationInfrastructureError
from app.db.mapper import from_row, to_row
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from tests.snapshotCore.support.fixtures import live_database, run_async


class HistoryRowTests(unittest.TestCase):
    def test_strict_constructor_and_mapper_roundtrip(self):
        row = TimeSnapshotHistoryRow("snapshot", "world", "operation", 1, b"payload", "a" * 64)
        names, values = to_row(row)
        self.assertEqual(tuple(type(value) for value in values), (str, str, str, int, bytes, str))
        stored = dict(zip(names, values, strict=True))
        self.assertEqual(from_row(TimeSnapshotHistoryRow, stored), row)
        self.assertEqual(from_row(TimeSnapshotHistoryRow, {**stored, "format_version": 2}).format_version, 2)
        self.assertEqual(from_row(TimeSnapshotHistoryRow, {**stored, "checksum": "b" * 64}).checksum, "b" * 64)
        for field, value in (("snapshot_id", ""), ("world_uid", " world"), ("operation_id", 123),
                             ("format_version", 0), ("format_version", True), ("format_version", "1"),
                             ("payload", "payload"), ("checksum", "A" * 64), ("checksum", "a" * 63),
                             ("checksum", "g" * 64), ("checksum", "a" * 64 + "\n")):
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValidationError) as caught:
                    from_row(TimeSnapshotHistoryRow, {**stored, field: value})
                self.assertEqual(caught.exception.errors()[0]["loc"], (field,))
        with self.assertRaises(ValidationError):
            TimeSnapshotHistoryRow("", "world", "operation", 1, b"payload", "a" * 64)

    def test_sql_read_shape_fault_preserves_cause_and_positive_version(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, *_ = bundle
                sql = "SELECT ? AS snapshot_id, ? AS world_uid, ? AS operation_id, ? AS format_version, ? AS payload, ? AS checksum"
                async with commits.read_scope() as scope:
                    row = await world._access.one_row(scope, TimeSnapshotHistoryRow, sql,
                        ("snapshot", "world", "operation", 2, b"payload", "a" * 64))
                    assert row is not None
                    self.assertEqual(row.format_version, 2)
                    self.assertEqual(row.payload, b"payload")
                    for values in (("", "world", "operation", 1, b"payload", "a" * 64),
                                   ("snapshot", "world", "operation", 0, b"payload", "a" * 64),
                                   ("snapshot", "world", "operation", 1, "payload", "a" * 64),
                                   ("snapshot", "world", "operation", 1, b"payload", "A" * 64)):
                        with self.assertRaises(PublicationInfrastructureError) as caught:
                            await world._access.one_row(scope, TimeSnapshotHistoryRow, sql, values)
                        self.assertIs(type(caught.exception), PublicationInfrastructureError)
                        self.assertIsInstance(caught.exception.__cause__, ValidationError)
        run_async(check())
