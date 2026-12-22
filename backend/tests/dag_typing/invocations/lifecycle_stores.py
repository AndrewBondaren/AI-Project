"""Two views of one execution with a shared, controllable lease clock."""

import asyncio
import sqlite3
from collections.abc import Awaitable, Callable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from unittest.mock import patch

from app.application.engine.runtime.invocations import memoryExecutionStore
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.dataModel.engine.dag.identity import ExecutionId
from app.db.repositories.sqlite.dagExecutions.executionStore import SQLiteExecutionStore


type Store = MemoryExecutionStore | SQLiteExecutionStore
LEASE = 30


@contextmanager
def execution_stores(sqlite: bool) -> Iterator[tuple[Store, Store, list[float]]]:
    clock = [100.0]
    if not sqlite:
        store = MemoryExecutionStore()
        with patch.object(memoryExecutionStore, "monotonic", lambda: clock[0]):
            yield store, store, clock
        return

    uri = f"file:dag_lifecycle_{id(clock)}?mode=memory&cache=shared"
    with closing(sqlite3.connect(uri, uri=True)) as first, closing(sqlite3.connect(uri, uri=True)) as second:
        for db in (first, second):
            db.create_function("unixepoch", 1, lambda _: clock[0])
        migration = Path(__file__).resolve().parents[3] / "app/db/migrations/0001_initial.sql"
        schema = migration.read_text(encoding="utf-8")
        start = schema.index("CREATE TABLE IF NOT EXISTS dag_executions (")
        first.execute(schema[start:schema.index(";", start)])
        yield SQLiteExecutionStore(first), SQLiteExecutionStore(second), clock


@contextmanager
def timed_stores(sqlite: bool, seconds: float = LEASE / 3 + 1) -> Iterator[tuple[Store, Store, Callable[[], Awaitable[None]]]]:
    """Advance asyncio timers and both storage clocks together."""
    loop = asyncio.get_running_loop()
    real_time = loop.time
    with execution_stores(sqlite) as (store, peer, clock):
        origin = clock[0]

        async def tick() -> None:
            clock[0] += seconds
            # Queue our wake-up behind the expired timers and their waiting tasks.
            await asyncio.sleep(0.001)

        with (patch.object(loop, "time", lambda: real_time() + clock[0] - origin),
              patch.object(loop, "slow_callback_duration", LEASE)):
            yield store, peer, tick


def ownership(store: Store, key: ExecutionId) -> tuple[str | None, int, float | None]:
    if isinstance(store, MemoryExecutionStore):
        entry = store._entries[key]
        return entry.owner, entry.fence, entry.lease_until
    owner, fence, until = store.db.execute(
        "SELECT owner_id, fence, lease_until FROM dag_executions WHERE execution_id=?", (key,),
    ).fetchone()
    return owner, fence, until
