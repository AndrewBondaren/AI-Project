"""SQLite constraints for immutable stage execution identities."""
import sqlite3
import unittest
from tests.snapshotCore.support.fixtures import new_database, operation, insert


class StageAttemptSchemaTests(unittest.TestCase):
    def test_exact_release_no_reservation_and_immutable_facts(self):
        conn = new_database()
        self.addCleanup(conn.close)
        operation(conn, "stage-schema", phase="preparing", bound=False)
        insert(conn, "artifact_stage_bindings", operation_id="stage-schema", stage_id="s",
               world_uid="w1", operation_kind="snapshot_apply", preparation_fingerprint="a" * 64,
               operation_fence=1, artifact_kind="blob", format_key="test.blob", format_version=1,
               content_hash="b" * 64, nbytes=1, row_count=None)
        insert(conn, "artifact_stage_generations", operation_id="stage-schema", stage_id="s",
               generation=1, predecessor_generation=None)
        insert(conn, "artifact_stage_acquisitions", operation_id="stage-schema", stage_id="s", generation=1, claim_id="claim")
        with self.assertRaises(sqlite3.IntegrityError):
            insert(conn, "artifact_stage_releases", operation_id="stage-schema", stage_id="s", generation=1, claim_id="foreign")
        insert(conn, "artifact_stage_releases", operation_id="stage-schema", stage_id="s", generation=1, claim_id="claim")
        for table in ("bindings", "generations", "acquisitions", "releases"):
            for statement in (f"DELETE FROM artifact_stage_{table}", f"UPDATE artifact_stage_{table} SET stage_id='other'"):
                with self.subTest(statement=statement), self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(statement)
        with self.assertRaises(sqlite3.IntegrityError):
            insert(conn, "artifact_stage_acquisitions", operation_id="stage-schema", stage_id="s", generation=1, claim_id="second")
        with self.assertRaises(sqlite3.IntegrityError):
            insert(conn, "artifact_stage_generations", operation_id="stage-schema", stage_id="s", generation=2, predecessor_generation=1)
