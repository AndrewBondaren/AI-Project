"""One periodic renewal per claim, including handoff and cancellation cleanup."""

import asyncio

from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import Claim


async def _settle[T](task: asyncio.Task[T]) -> T:
    cancelled = False
    while not task.done():
        try:
            await asyncio.wait((task,))
        except asyncio.CancelledError:
            cancelled = True
    result = task.result()
    if cancelled:
        raise asyncio.CancelledError
    return result


class ExecutionLease:
    def __init__(self, options: InvocationOptions, claim: Claim) -> None:
        self.claim = claim
        self._options = options
        self._stop = asyncio.Event()
        owner = asyncio.current_task()
        if owner is None:
            raise RuntimeError("lease requires an execution task")
        self._heartbeat = asyncio.create_task(self._renew(owner))

    async def _renew(self, owner: asyncio.Task[object]) -> None:
        interval = self._options.lease_seconds / 3
        if self._options.interaction is not None:
            interval = min(interval, 1.0)
        try:
            while not self._stop.is_set():
                try:
                    async with asyncio.timeout(interval):
                        await self._stop.wait()
                except TimeoutError:
                    if not self._stop.is_set():
                        await self._options.store.renew(self.claim, self._options.lease_seconds)
        except Exception:
            if not self._stop.is_set():
                owner.cancel()
            raise

    async def run[T](self, worker: asyncio.Task[T]) -> T:
        try:
            await asyncio.wait((worker,))
        except asyncio.CancelledError:
            worker.cancel()
            await _settle(worker)
            raise
        return worker.result()

    async def close(self) -> None:
        self._stop.set()
        try:
            await _settle(self._heartbeat)
        finally:
            await _settle(asyncio.create_task(self._options.store.release(self.claim)))
