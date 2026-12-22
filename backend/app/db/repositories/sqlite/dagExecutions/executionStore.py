import sqlite3
from uuid import UUID
from app.ids import runtime_uid
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError
from hashlib import sha256

from app.application.engine.contracts.invocation.executionStore import (
    Checkpoint, CheckpointChanged, CheckpointVersion as Version, Claim, CloseReceipt, OwnershipConflict, RestoreFailure,
)
from app.dataModel.engine.dag.identity import ExecutionId, WaitId
from app.dataModel.engine.dag.invocations.record import ExecutionCheckpointStatus, ExecutionStopIntent, InvocationStatus, StopOutcome


_checkpoint_status = TypeAdapter[ExecutionCheckpointStatus](ExecutionCheckpointStatus)


class _StoppedCheckpoint(BaseModel):
    model_config = ConfigDict(ser_json_bytes="base64", val_json_bytes="base64", extra="forbid")
    graph_blob: bytes
    intent: ExecutionStopIntent


class SQLiteExecutionStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.db = connection

    def _transaction(self) -> sqlite3.Connection:
        if self.db.in_transaction:
            raise RuntimeError("execution store requires a connection without an active transaction")
        return self.db

    def _ensure_identity(self) -> UUID:
        self.db.execute("CREATE TABLE IF NOT EXISTS dag_store_identity "
                        "(singleton INTEGER PRIMARY KEY CHECK(singleton=1), store_id TEXT NOT NULL)")
        self.db.execute("INSERT OR IGNORE INTO dag_store_identity VALUES (1,?)", (runtime_uid(),))
        return UUID(self.db.execute("SELECT store_id FROM dag_store_identity WHERE singleton=1").fetchone()[0])

    async def get_store_id(self) -> UUID:
        """Return the durable namespace, including before the first execution or stop."""
        with self._transaction():
            self.db.execute("BEGIN IMMEDIATE")
            return self._ensure_identity()

    async def create(self, execution_id: ExecutionId, blob: bytes) -> None:
        with self._transaction():
            self.db.execute(
                "INSERT INTO dag_executions(execution_id,schema_version,revision,fence,status,checkpoint_blob,checksum)"
                " VALUES (?,?,0,0,?,?,?) ON CONFLICT(execution_id) DO NOTHING",
                (execution_id, Version.ACTIVE, InvocationStatus.READY, blob, sha256(blob).hexdigest()),
            )

    async def load(self, execution_id: ExecutionId) -> Checkpoint:
        return self._read(execution_id)

    async def load_claimed(self, claim: Claim) -> Checkpoint:
        return self._read(claim.execution_id, claim)

    def _read(self, execution_id: ExecutionId, claim: Claim | None = None) -> Checkpoint:
        row = self.db.execute(
            "SELECT schema_version,revision,status,checkpoint_blob,checksum,owner_id,fence,lease_until>unixepoch('subsec') "
            "FROM dag_executions WHERE execution_id=?",
            (execution_id,),
        ).fetchone()
        if row is None:
            raise KeyError(execution_id)
        raw_version, revision, status, blob, checksum, owner, fence, live = row
        if claim is not None and ((owner, fence) != (claim.owner_id, claim.fence) or not live):
            raise OwnershipConflict(execution_id)
        try:
            version = Version(raw_version)
            checked_status = _checkpoint_status.validate_python(status)
        except ValueError as exc:
            raise RestoreFailure("unsupported execution checkpoint") from exc
        if not isinstance(blob, bytes) or sha256(blob).hexdigest() != checksum:
            raise RestoreFailure("unsupported or corrupt execution checkpoint")
        if version not in (Version.LEGACY, Version.ACTIVE):
            final = version in (Version.LEGACY_FINAL, Version.FINAL)
            try:
                stopped = _StoppedCheckpoint.model_validate_json(blob)
            except ValidationError as exc:
                raise RestoreFailure("invalid stopped checkpoint") from exc
            if stopped.intent.execution_id != execution_id or stopped.intent.stop_revision + final != revision:
                raise RestoreFailure("stop intent revision mismatch")
            identity = self.db.execute("SELECT store_id FROM dag_store_identity WHERE singleton=1").fetchone()
            if identity is None or identity[0] != str(stopped.intent.store_id):
                raise RestoreFailure("stop intent identity mismatch")
            return Checkpoint(revision, checked_status, stopped.graph_blob, stopped.intent,
                              revision if final else None, version=version, envelope_checksum=checksum)
        return Checkpoint(revision, checked_status, blob, version=version, envelope_checksum=checksum)

    async def claim(self, execution_id: ExecutionId, owner_id: str, seconds: int, *,
                    expected: Checkpoint | None = None) -> Claim:
        if seconds <= 0 or not owner_id:
            raise ValueError("claim requires an owner and positive duration")
        if expected is None:
            expected = await self.load(execution_id)
        with self._transaction():
            self.db.execute("BEGIN IMMEDIATE")
            current = self._read(execution_id)
            if current != expected:
                raise CheckpointChanged(execution_id)
            if current.final_revision is not None:
                raise OwnershipConflict(execution_id)
            row = self.db.execute(
                "UPDATE dag_executions SET owner_id=?,fence=fence+1,lease_until=unixepoch('subsec')+? "
                "WHERE execution_id=? AND (owner_id IS NULL OR lease_until<=unixepoch('subsec')) RETURNING fence",
                (owner_id, seconds, execution_id),
            ).fetchone()
            if row is None:
                raise OwnershipConflict(execution_id)
            return Claim(execution_id, owner_id, row[0])

    async def record_stop_intent(self, claim: Claim, revision: int, outcome: StopOutcome) -> ExecutionStopIntent:
        with self._transaction():
            self.db.execute("BEGIN IMMEDIATE")
            ownership = (claim.execution_id, claim.owner_id, claim.fence)
            owned = "execution_id=? AND owner_id=? AND fence=? AND lease_until>unixepoch('subsec')"
            if not self.db.execute(f"SELECT 1 FROM dag_executions WHERE {owned}", ownership).fetchone():
                raise OwnershipConflict(claim.execution_id)
            saved = await self.load(claim.execution_id)
            if saved.stop_intent is not None:
                return saved.replay_stop(revision, outcome)
            if saved.revision != revision:
                raise OwnershipConflict(claim.execution_id)
            store_id = self._ensure_identity()
            intent = ExecutionStopIntent(store_id=store_id, execution_id=claim.execution_id,
                                         stop_revision=revision + 1, outcome=outcome)
            blob = _StoppedCheckpoint(graph_blob=saved.blob, intent=intent).model_dump_json().encode()
            updated = self.db.execute(
                f"UPDATE dag_executions SET schema_version=?, revision=revision+1, checkpoint_blob=?, checksum=? "
                f"WHERE {owned} AND revision=?", (Version.STOPPING, blob, sha256(blob).hexdigest(), *ownership, revision),
            )
            if updated.rowcount != 1:
                raise OwnershipConflict(claim.execution_id)
            return intent

    async def finalize(self, claim: Claim, revision: int, closed: CloseReceipt) -> Checkpoint:
        with self._transaction():
            self.db.execute("BEGIN IMMEDIATE")
            saved = await self.load(claim.execution_id)
            intent = saved.confirm_closed(revision, closed)
            target = Version.LEGACY_FINAL if saved.version == Version.LEGACY_STOPPING else Version.FINAL
            updated = self.db.execute(
                "UPDATE dag_executions SET schema_version=?,revision=revision+1 WHERE schema_version IN (?,?) "
                "AND execution_id=? AND owner_id=? AND fence=? AND revision=? AND lease_until>unixepoch('subsec')",
                (target, Version.LEGACY_STOPPING, Version.STOPPING, claim.execution_id, claim.owner_id, claim.fence, revision),
            )
            if updated.rowcount != 1:
                raise OwnershipConflict(claim.execution_id)
            return Checkpoint(revision + 1, saved.status, saved.blob, intent, revision + 1,
                              version=target, envelope_checksum=saved.envelope_checksum)

    async def checkpoint(self, claim: Claim, revision: int, status: ExecutionCheckpointStatus, blob: bytes) -> int:
        with self._transaction():
            cursor = self.db.execute(
                "UPDATE dag_executions SET schema_version=?,revision=revision+1,status=?,checkpoint_blob=?,checksum=? "
                "WHERE schema_version IN (?,?) AND execution_id=? AND owner_id=? AND fence=? AND revision=? AND lease_until>unixepoch('subsec')",
                (Version.ACTIVE, status, blob, sha256(blob).hexdigest(), Version.LEGACY, Version.ACTIVE,
                 claim.execution_id, claim.owner_id, claim.fence, revision),
            )
            if cursor.rowcount != 1:
                raise OwnershipConflict(claim.execution_id)
        return revision + 1

    async def cancel_child(self, execution_id: ExecutionId, revision: int, wait_id: WaitId) -> bool:
        with self._transaction():
            saved = await self.load(execution_id)
            if saved.stop_intent is not None or saved.revision != revision:
                return False
            updated = saved.with_cancelled_child(wait_id)
            cursor = self.db.execute(
                "UPDATE dag_executions SET schema_version=?,revision=revision+1,status=?,checkpoint_blob=?,checksum=? "
                "WHERE schema_version=? AND execution_id=? AND revision=? AND checkpoint_blob=? AND checksum=?",
                (Version.ACTIVE, updated.status, updated.blob, sha256(updated.blob).hexdigest(),
                 saved.version, execution_id, revision, saved.blob, saved.envelope_checksum),
            )
            return cursor.rowcount == 1

    async def cancel(self, execution_id: ExecutionId, revision: int, blob: bytes) -> bool:
        with self._transaction():
            cursor = self.db.execute(
                "UPDATE dag_executions SET schema_version=?,revision=revision+1,status=?,checkpoint_blob=?,checksum=?,"
                "fence=fence+1,owner_id=NULL,lease_until=NULL WHERE schema_version IN (?,?) AND execution_id=? AND revision=?",
                (Version.ACTIVE, InvocationStatus.CANCELLED, blob, sha256(blob).hexdigest(),
                 Version.LEGACY, Version.ACTIVE, execution_id, revision),
            )
            return cursor.rowcount == 1

    async def renew(self, claim: Claim, seconds: int) -> None:
        if seconds <= 0:
            raise ValueError("lease duration must be positive")
        with self._transaction():
            cursor = self.db.execute(
                "UPDATE dag_executions SET lease_until=unixepoch('subsec')+? WHERE execution_id=? AND owner_id=? "
                "AND fence=? AND (schema_version IN (?,?) OR lease_until>unixepoch('subsec'))",
                (seconds, claim.execution_id, claim.owner_id, claim.fence, Version.LEGACY, Version.ACTIVE),
            )
            if cursor.rowcount != 1:
                raise OwnershipConflict(claim.execution_id)

    async def release(self, claim: Claim) -> None:
        with self._transaction():
            cursor = self.db.execute(
                "UPDATE dag_executions SET owner_id=NULL,lease_until=NULL WHERE execution_id=? AND owner_id=? AND fence=?",
                (claim.execution_id, claim.owner_id, claim.fence),
            )
            if cursor.rowcount != 1:
                raise OwnershipConflict(claim.execution_id)
