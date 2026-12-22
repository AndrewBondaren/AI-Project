"""An expired owner must not start more work after a peer has taken over."""

import asyncio
import unittest
from itertools import product
from unittest.mock import patch

from app.application.engine.contracts.executionBindings import PassStage
from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import OwnershipConflict, RestoreFailure
from app.application.engine.runtime.invocations.sessionFrame import SessionFrame
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.invocations.record import ExecutionResponseStatus, InvocationGraph, InvocationStatus
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.lifecycle_stores import LEASE, Store, execution_stores, ownership
from tests.dag_typing.invocations.test_input_wait import OPTIONS


KEY = ExecutionId("checkpoint-takeover")


def boundary(blob: bytes) -> str:
    graph = InvocationGraph.model_validate_json(blob)
    status = graph.checkpoint_status()
    if status == InvocationStatus.SUCCEEDED and graph.session is not None:
        frame = SessionFrame.model_validate_json(graph.session)
        assert frame.cursor is not None
        return frame.cursor.stage.name
    return status.name


async def run(store: Store, route: str, *, peer: bool):
    if route == "direct":
        executor, plan = world.runtime()
        return await executor.run_invocation(
            plan, KEY, world.Pipeline.id, PlanRevision("1"), store, owner="peer" if peer else "first",
            workers=1, invocation_limit=16, lease_seconds=LEASE,
        )
    options = InvocationOptions(store, 1, 16, lease_seconds=LEASE, identity_required=route == "fresh")
    with patch.object(world, "InvocationOptions", return_value=options):
        engine = world.runtime(store=store)
    if peer:
        return await engine.resume(KEY, max_passes=1, options=OPTIONS)
    return await engine.run(KEY, TaskType.INTENT_DETECTION, max_passes=1, options=OPTIONS)


class CheckpointTakeoverTests(unittest.IsolatedAsyncioTestCase):
    async def test_direct(self):
        await self.check_boundaries("direct", ("RUNNING", "SUCCEEDED"))

    async def test_recoverable(self):
        await self.check_boundaries("recoverable", ("READY", "RUNNING", *(s.name for s in PassStage), "COMPLETED"))

    async def test_fresh_identity(self):
        await self.check_boundaries("fresh", ("READY", "RUNNING", *(s.name for s in PassStage), "COMPLETED"))

    async def check_boundaries(self, route, boundaries):
        for sqlite, point, after in product((False, True), boundaries, (False, True)):
            with self.subTest(sqlite=sqlite, point=point, after=after), execution_stores(sqlite) as stores:
                await self.race(route, point, after, *stores)

    async def race(self, route, point, after, store, peer, clock):
        reached, proceed = asyncio.Event(), asyncio.Event()
        events = []
        checkpoint = store.checkpoint

        async def pause(claim, revision, status, blob):
            if reached.is_set() or boundary(blob) != point:
                return await checkpoint(claim, revision, status, blob)
            if after:
                saved = await checkpoint(claim, revision, status, blob)
            reached.set()
            await proceed.wait()
            if after:
                return saved
            return await checkpoint(claim, revision, status, blob)

        async def start(node, payload):
            events.append("start")
            return world.Complete(world.Text(text="ok"))

        async def apply(hooks, view):
            events.append("apply_effects")

        with (patch.object(store, "checkpoint", pause), patch.object(world.Pipeline, "start", start),
              patch.object(world.PipelineHooks, "apply_effects", apply)):
            first = asyncio.create_task(run(store, route, peer=False))
            barrier = asyncio.create_task(reached.wait())
            try:
                await asyncio.wait((first, barrier), timeout=5, return_when=asyncio.FIRST_COMPLETED)
                if first.done():
                    first.result()
                self.assertTrue(reached.is_set(), "checkpoint not reached")
                current = await peer.load(KEY)
                owner, fence, until = ownership(peer, KEY)
                self.assertIsNotNone(owner)
                self.assertGreater(until, clock[0])
                before = events.copy()
                if route == "fresh" and current.status == ExecutionResponseStatus.COMPLETED:
                    self.assertTrue((await run(peer, route, peer=True)).ok)
                else:
                    with self.assertRaises(RestoreFailure if route == "fresh" else OwnershipConflict):
                        await run(peer, route, peer=True)
                self.assertEqual(events, before)
                self.assertEqual(await peer.load(KEY), current)
                self.assertEqual(ownership(peer, KEY), (owner, fence, until))

                clock[0] = until + 1
                if route == "fresh":
                    # Identity policy excludes resuming active work. Only the store can take the lease.
                    winner = await peer.claim(KEY, "peer", LEASE, expected=current)
                    await peer.release(winner)
                    self.assertEqual(await peer.load(KEY), current)
                else:
                    result = await run(peer, route, peer=True)
                    if route == "direct":
                        self.assertEqual(result.status, InvocationStatus.SUCCEEDED)
                    else:
                        self.assertEqual(result.data, world.Text(text="ok"))
                    self.assertIn("start", events)
                    if route != "direct":
                        self.assertIn("apply_effects", events)
                completed = await peer.load(KEY)
                self.assertGreaterEqual(completed.revision, current.revision)
                self.assertEqual(ownership(peer, KEY)[:2], (None, fence + 1))
                # Recovery may replay an unfinished operation. The old worker must start nothing new.
                at_takeover = events.copy()
                proceed.set()
                with self.assertRaises(OwnershipConflict):
                    await asyncio.wait_for(first, timeout=5)
                self.assertEqual(await peer.load(KEY), completed)
                self.assertEqual(ownership(peer, KEY)[:2], (None, fence + 1))
                self.assertEqual(events, at_takeover)
            finally:
                proceed.set()
                barrier.cancel()
                first.cancel()
                await asyncio.gather(first, barrier, return_exceptions=True)
