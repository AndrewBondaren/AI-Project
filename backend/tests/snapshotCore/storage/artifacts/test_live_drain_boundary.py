"""Cancellation must wait for physical workers without losing drain failures."""

import asyncio
import threading
import unittest

from app.application.artifacts.errors import ArtifactLiveDrainError, ArtifactLiveDrainUnknown
from app.storage.artifacts.blobBackend import ContentAddressedBlobBackend


class LiveWorkerDrainTests(unittest.IsolatedAsyncioTestCase):
    async def run_cancelled_worker(self, failure):
        started = asyncio.Event()
        finish = threading.Event()
        loop = asyncio.get_running_loop()

        def worker():
            loop.call_soon_threadsafe(started.set)
            if not finish.wait(5):
                raise AssertionError("test failed to release worker")
            if failure is not None:
                raise failure

        task = asyncio.create_task(ContentAddressedBlobBackend._io(worker))
        await asyncio.wait_for(started.wait(), 5)
        try:
            task.cancel()
            await asyncio.sleep(0)
            task.cancel()
            await asyncio.sleep(0)
            self.assertFalse(task.done(), "cancellation cannot stand in for worker completion")
        finally:
            finish.set()
        return task

    async def test_repeated_cancel_waits_for_worker(self):
        task = await self.run_cancelled_worker(None)
        with self.assertRaises(asyncio.CancelledError):
            await task

    async def test_cancel_preserves_cleanup_fault(self):
        failure = ArtifactLiveDrainError("unlink failed")
        task = await self.run_cancelled_worker(failure)
        with self.assertRaises(ArtifactLiveDrainError) as raised:
            await task
        self.assertIs(raised.exception, failure)

    async def test_cancel_preserves_unknown_drain(self):
        failure = ArtifactLiveDrainUnknown("release acknowledgement unknown")
        task = await self.run_cancelled_worker(failure)
        with self.assertRaises(ArtifactLiveDrainUnknown) as raised:
            await task
        self.assertIs(raised.exception, failure)


if __name__ == "__main__":
    unittest.main()
