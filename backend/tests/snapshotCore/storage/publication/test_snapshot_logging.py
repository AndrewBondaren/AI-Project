"""Snapshot admission events delivered through the real shared file sink."""
import io
import json
import logging
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from app.application.publication.errors import OperationBusyError
from app.application.worldSnapshot.service.snapshotPublicationAdmission import SnapshotPublicationAdmission
from app.core.logging.context import request_id_var
from app.core.logging.contracts import UnknownLogConsumerError
from app.core.loggingConfig import setup_logging, _remove_facade_handlers
from tests.snapshotCore.support.fixtures import live_database, live_started, live_tick, run_async


class SnapshotLoggingTests(unittest.TestCase):
    def test_real_sink_admission_busy_replay_and_logging_failure(self):
        async def check(root):
            async with live_database() as bundle:
                operations = bundle[5]
                await live_started(bundle)
                _, committed = await live_tick(bundle, "published")
                admission = SnapshotPublicationAdmission(operations.result_binding, operations)
                await admission.claim("pending", "w1", "a" * 64, "b" * 64)
                with self.assertRaises(OperationBusyError):
                    await admission.claim("pending", "w1", "a" * 64, "b" * 64)
                replay = await admission.claim("published", "w1", "a" * 64, "b" * 64)
                self.assertEqual(replay, committed)
                rows = [json.loads(line) for line in
                    (root / "world_snapshot/snapshotLifecycle.log").read_text(encoding="utf-8").splitlines()]
                self.assertEqual([row["activity"] for row in rows],
                    ["apply_started", "operation_busy", "operation_recovered"])
                self.assertEqual([row["level"] for row in rows], ["DEBUG", "DEBUG", "INFO"])
                self.assertTrue(all(row["request_id"] == "snapshot-request" for row in rows))
                self.assertEqual([row["operation_id"] for row in rows], ["pending", "pending", "published"])
                self.assertTrue(all(row["request_fingerprint"] == "b" * 64 for row in rows))
                self.assertEqual(rows[2]["snapshot_id"], committed.committed.world_snapshot.snapshot_id)
                runtime = root / "core/runtime.log"
                if runtime.exists():
                    self.assertNotIn('"logger": "app.snapshot"', runtime.read_text(encoding="utf-8"))
                for failure in (OSError("sink unavailable"), UnknownLogConsumerError("app.snapshot")):
                    with patch("app.application.worldSnapshot.logging.snapshotLog._LOGGER.log",
                               side_effect=failure) as write:
                        self.assertEqual(await admission.claim("published", "w1", "a" * 64, "b" * 64), committed)
                        write.assert_called_once()
                self.assertEqual(len((root / "world_snapshot/snapshotLifecycle.log").read_text(
                    encoding="utf-8").splitlines()), 3)
                rejected = await admission.claim("published", "w1", "a" * 64, "c" * 64)
                self.assertIsNone(rejected.committed)
                self.assertEqual(rejected.request_fingerprint, "c" * 64)
                rows = [json.loads(line) for line in
                    (root / "world_snapshot/snapshotLifecycle.log").read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(rows), 4)
                row = rows[-1]
                self.assertEqual(row["activity"], "apply_rejected")
                self.assertEqual(row["level"], "WARNING")
                self.assertEqual(row["operation_id"], "published")
                self.assertEqual(row["world_uid"], "w1")
                self.assertEqual(row["request_id"], "snapshot-request")
                self.assertEqual(row["request_fingerprint"], "c" * 64)
                self.assertIsNone(row["snapshot_id"])
                self.assertIsNone(row["timeline_id"])
                with patch("app.application.worldSnapshot.logging.snapshotLog._LOGGER.log",
                           side_effect=OSError("sink unavailable")) as write:
                    self.assertEqual(await admission.claim("published", "w1", "a" * 64, "c" * 64), rejected)
                    write.assert_called_once()
                self.assertEqual(await admission.claim("published", "w1", "a" * 64, "b" * 64), committed)

        previous_level = logging.getLogger().level
        token = request_id_var.set("snapshot-request")
        try:
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                try:
                    setup_logging(level=logging.DEBUG, logs_dir=root, stream=io.StringIO())
                    run_async(check(root))
                finally:
                    _remove_facade_handlers()
        finally:
            request_id_var.reset(token)
            logging.getLogger().setLevel(previous_level)
