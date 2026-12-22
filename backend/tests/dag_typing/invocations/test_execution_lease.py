"""RT-02 and RT-03: one renewable claim from admission through cleanup."""

import asyncio
import unittest
from itertools import product
from unittest.mock import patch

from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import (
    CloseReceipt, ExecutionStore, OwnershipConflict, RestoreFailure,
)
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.execution.nodeOutcome import LevelDecision
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.executionPhase import ExecutionPhase
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.invocations.record import ExecutionResponseStatus, InvocationStatus
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.calls import test_pass
from tests.dag_typing.invocations.lifecycle_stores import LEASE, execution_stores, ownership, timed_stores
from tests.dag_typing.invocations.test_input_wait import OPTIONS


KEY = ExecutionId("lease-lifecycle")
REVISION = PlanRevision("1")
ROUTES = ("direct", "fresh", "run", "resume")


def engine(store: ExecutionStore, *, fresh: bool = False):
    settings = InvocationOptions(store, 1, 16, lease_seconds=LEASE, identity_required=fresh)
    with patch.object(world, "InvocationOptions", return_value=settings):
        return world.runtime(store=store)


async def direct(store: ExecutionStore, owner: str):
    executor, plan = world.runtime()
    return await executor.run_invocation(plan, KEY, world.Pipeline.id, REVISION, store,
                                         owner=owner, workers=1, invocation_limit=16, lease_seconds=LEASE)


async def launch(store: ExecutionStore, route: str):
    if route == "direct":
        return await direct(store, "first")
    if route == "resume":
        # Persist a genuine initial session and interrupt before the first claim.
        with patch.object(store, "claim", side_effect=world.Crash):
            try:
                await engine(store).run(KEY, TaskType.INTENT_DETECTION, max_passes=1, options=OPTIONS)
            except world.Crash:
                pass
            else:
                raise AssertionError("initial claim was bypassed")
        return await engine(store).resume(KEY, max_passes=1, options=OPTIONS)
    return await engine(store, fresh=route == "fresh").run(
        KEY, TaskType.INTENT_DETECTION, max_passes=1, options=OPTIONS,
    )


class ExecutionLeaseTests(unittest.IsolatedAsyncioTestCase):
    async def compete(self, peer: ExecutionStore, route: str):
        try:
            if route == "direct":
                return (await direct(peer, "second")).status
            if route == "fresh":
                # Live identity cannot be restored. Check the actual lease separately.
                with self.assertRaisesRegex(RestoreFailure, "identity-required"):
                    await engine(peer, fresh=True).resume(KEY, max_passes=1, options=OPTIONS)
                claim = await peer.claim(KEY, "second", LEASE)
                await peer.release(claim)
                return claim
            return await engine(peer).resume(KEY, max_passes=1, options=OPTIONS)
        except OwnershipConflict:
            return OwnershipConflict

    async def test_single_periodic_renewal_while_node_is_running(self):
        for sqlite, route in product((False, True), ROUTES):
            with self.subTest(sqlite=sqlite, route=route), timed_stores(sqlite) as (store, peer, tick):
                started, finish = asyncio.Event(), asyncio.Event()

                async def slow_start(node, payload):
                    if not started.is_set():
                        started.set()
                        await finish.wait()
                    return world.Complete(world.Text(text="done"))

                with (patch.object(world.Pipeline, "start", slow_start),
                      patch.object(store, "renew", wraps=store.renew) as renew,
                      patch.object(world.PipelineHooks, "apply_effects") as effects):
                    task = asyncio.create_task(launch(store, route))
                    try:
                        await asyncio.wait_for(started.wait(), 5)
                        before = await peer.load(KEY)
                        self.assertEqual(before.status, InvocationStatus.RUNNING)
                        claim = renew.await_args.args[0]
                        self.assertEqual(ownership(peer, KEY)[:2], (claim.owner_id, claim.fence))
                        # No checkpoint writes between the barriers. Count only this interval.
                        renew.reset_mock()
                        await tick()
                        periodic = [call.args[0] for call in renew.await_args_list]
                        self.assertEqual(await peer.load(KEY), before)
                        contender = await asyncio.wait_for(self.compete(peer, route), 5)
                    finally:
                        finish.set()
                        result = await asyncio.wait_for(task, 5)
                    final = await peer.load(KEY)
                    self.assertIs(contender, OwnershipConflict)
                    self.assertEqual(ownership(peer, KEY)[:2], (None, claim.fence))
                    self.assertGreater(final.revision, before.revision)
                    if route == "direct":
                        self.assertEqual(result.status, InvocationStatus.SUCCEEDED)
                        self.assertEqual(final.status, InvocationStatus.SUCCEEDED)
                        effects.assert_not_awaited()
                    else:
                        self.assertEqual(result.data, world.Text(text="done"))
                        self.assertEqual(final.status, ExecutionResponseStatus.COMPLETED)
                        effects.assert_awaited_once()
                    self.assertEqual(periodic, [claim])

    async def test_cancel_releases_only_after_cleanup(self):
        for sqlite, route in product((False, True), ROUTES):
            with self.subTest(sqlite=sqlite, route=route), execution_stores(sqlite) as (store, peer, clock):
                started, cleaned = asyncio.Event(), asyncio.Event()
                release = store.release
                releases = []

                async def wait_for_cancel(node, payload):
                    started.set()
                    try:
                        await asyncio.Future()
                    finally:
                        cleaned.set()

                async def check_release(claim):
                    self.assertTrue(cleaned.is_set())
                    self.assertGreater(ownership(peer, KEY)[2], clock[0])
                    with self.assertRaises(OwnershipConflict):
                        await peer.claim(KEY, "second", LEASE)
                    await release(claim)
                    releases.append(claim)

                with (patch.object(world.Pipeline, "start", wait_for_cancel),
                      patch.object(store, "release", check_release),
                      patch.object(world.PipelineHooks, "apply_effects") as effects):
                    task = asyncio.create_task(launch(store, route))
                    try:
                        await asyncio.wait_for(started.wait(), 5)
                        with self.assertRaises(OwnershipConflict):
                            await peer.claim(KEY, "second", LEASE)
                        task.cancel()
                        with self.assertRaises(asyncio.CancelledError):
                            await asyncio.wait_for(task, 5)
                    finally:
                        task.cancel()
                        await asyncio.gather(task, return_exceptions=True)
                    effects.assert_not_awaited()

                self.assertEqual(len(releases), 1)
                saved = await peer.load(KEY)
                successor = await peer.claim(KEY, "second", LEASE, expected=saved)
                self.assertEqual(successor.fence, releases[0].fence + 1)
                self.assertEqual(await peer.load_claimed(successor), saved)
                await peer.release(successor)
                self.assertIsNone(ownership(peer, KEY)[0])

    async def test_cancel_holds_claim_until_cleanup_even_after_repeated_cancel(self):
        for sqlite, route, repeat in product((False, True), ROUTES, (False, True)):
            with (self.subTest(sqlite=sqlite, route=route, repeat=repeat),
                  timed_stores(sqlite) as (store, peer, tick)):
                started, draining, finish = asyncio.Event(), asyncio.Event(), asyncio.Event()
                events = []

                async def blocked_start(node, payload):
                    if started.is_set():
                        events.append("second start")
                        return world.Complete(world.Text(text="second"))
                    events.append("first start")
                    started.set()
                    try:
                        await finish.wait()
                    finally:
                        draining.set()
                        await finish.wait()
                        events.append("cleaned")

                loop = asyncio.get_running_loop()
                with (patch.object(loop, "call_exception_handler") as unhandled,
                      patch.object(world.Pipeline, "start", blocked_start),
                      patch.object(world.PipelineHooks, "apply_effects") as effects):
                    task = asyncio.create_task(launch(store, route))
                    try:
                        await asyncio.wait_for(started.wait(), 5)
                        before = await peer.load(KEY)
                        owner, fence, expiry = ownership(peer, KEY)
                        self.assertEqual(before.status, InvocationStatus.RUNNING)
                        self.assertIsNotNone(owner)
                        task.cancel()
                        await asyncio.wait_for(draining.wait(), 5)
                        self.assertIs(await asyncio.wait_for(self.compete(peer, route), 5), OwnershipConflict)
                        if repeat:
                            task.cancel()
                        for _ in range(3):
                            await tick()
                        self.assertFalse(task.done())
                        contender = await asyncio.wait_for(self.compete(peer, route), 5)
                        during = ownership(peer, KEY)
                        observed = await peer.load(KEY)
                    finally:
                        finish.set()
                        first, = await asyncio.wait_for(asyncio.gather(task, return_exceptions=True), 5)
                    final = await peer.load(KEY)
                    if during[1] != fence:
                        self.assertEqual(final, observed, "cancelled worker overwrote its successor")
                    self.assertEqual(
                        (events, contender, type(first), effects.await_count, during[:2],
                         [call.args[0]["message"] for call in unhandled.call_args_list]),
                        (["first start", "cleaned"], OwnershipConflict, asyncio.CancelledError, 0, (owner, fence), []),
                        f"final revision={final.revision}, status={final.status}, owner={ownership(peer, KEY)}",
                    )
                    self.assertGreater(during[2], expiry)
                    self.assertEqual(observed, before)
                    self.assertEqual(ownership(peer, KEY)[:2], (None, fence))
                    if route == "direct":
                        self.assertEqual(final, before)
                    else:
                        self.assertGreater(final.revision, before.revision)
                        self.assertEqual(final.status, InvocationStatus.CANCELLED)

    async def test_claim_survives_handoff_to_standalone_publication(self):
        await self.check_publication((False, True), lose_claim=False)

    async def test_stale_owner_cannot_publish_after_handoff(self):
        await self.check_publication((True,), lose_claim=True)

    async def check_publication(self, delays, *, lose_claim):
        for sqlite, slow in product((False, True), delays):
            stores = execution_stores(sqlite) if lose_claim else timed_stores(sqlite)
            with self.subTest(sqlite=sqlite, slow=slow), stores as (store, peer, clock):
                with patch.object(test_pass, "InvocationOptions", return_value=InvocationOptions(store, 1, 1, LEASE)):
                    registry, compiler, executor = test_pass.workflow(store, world.Source())
                plan = compiler.compile(world.GraphRuleState(), invocation_root=world.Source.id)
                state = ExecutionState(KEY, registry)
                load = store.load
                reloading, finish = asyncio.Event(), asyncio.Event()

                async def reload(key):
                    saved = await load(key)
                    if saved.status == InvocationStatus.SUCCEEDED and not reloading.is_set():
                        reloading.set()
                        await finish.wait()
                    return saved

                with patch.object(store, "load", reload):
                    task = asyncio.create_task(executor.run_python_phase(plan, state, ExecutionPhase.PRE_LLM, REVISION))
                    try:
                        await asyncio.wait_for(reloading.wait(), 5)
                        owner, fence, _ = ownership(peer, KEY)
                        self.assertIsNotNone(owner)
                        self.assertFalse(state.catalog.current_outputs)
                        if isinstance(clock, list):
                            clock[0] += LEASE + 1
                        elif slow:
                            for _ in range(3):
                                await clock()
                        saved = await load(KEY)
                        try:
                            other = await peer.claim(KEY, "second", LEASE)
                        except OwnershipConflict:
                            other = None
                    finally:
                        finish.set()
                        result, = await asyncio.wait_for(asyncio.gather(task, return_exceptions=True), 5)
                if other is not None:
                    self.assertEqual(await peer.load_claimed(other), saved)
                    await peer.release(other)
                    self.assertFalse(state.catalog.current_outputs,
                                     f"published under lost fence {fence}, successor={other}, first={result!r}")
                if lose_claim:
                    self.assertIsNotNone(other)
                    self.assertIsInstance(result, OwnershipConflict)
                    continue
                self.assertEqual((other, result), (None, LevelDecision.CONTINUE))
                self.assertEqual([output.node_id for output in state.catalog.current_outputs], [world.Source.id])
                self.assertEqual(ownership(peer, KEY)[:2], (None, fence))

    async def test_claim_survives_slow_close_and_finalize(self):
        for sqlite, stage in product((False, True), ("close", "finalize")):
            with self.subTest(sqlite=sqlite, stage=stage), timed_stores(sqlite) as (store, peer, tick):
                waiting, finish = asyncio.Event(), asyncio.Event()
                commit = store.finalize

                class Pack:
                    receipt = None

                    async def read_closed(self, command):
                        return self.receipt

                    async def close(self, command):
                        if stage == "close":
                            waiting.set()
                            await finish.wait()
                        self.receipt = CloseReceipt(command.store_id, command.execution_id, command.stop_revision)
                        return self.receipt

                async def finalize(claim, revision, closed):
                    if stage == "finalize":
                        waiting.set()
                        await finish.wait()
                    return await commit(claim, revision, closed)

                pack = Pack()
                first = world.runtime(store=store, lease_seconds=LEASE, pack_closer=pack)
                second = world.runtime(store=peer, lease_seconds=LEASE, pack_closer=pack)
                with (patch.object(store, "finalize", finalize),
                      patch.object(world.PipelineHooks, "apply_effects") as effects):
                    task = asyncio.create_task(first.run(KEY, TaskType.INTENT_DETECTION, max_passes=1, options=OPTIONS))
                    try:
                        await asyncio.wait_for(waiting.wait(), 5)
                        before = await peer.load(KEY)
                        owner, fence, expiry = ownership(peer, KEY)
                        self.assertIsNotNone(before.stop_intent)
                        for _ in range(3):
                            await tick()
                        with self.assertRaises(OwnershipConflict):
                            await asyncio.wait_for(second.resume(KEY, max_passes=1, options=OPTIONS), 5)
                        self.assertEqual(await peer.load(KEY), before)
                        self.assertEqual(ownership(peer, KEY)[:2], (owner, fence))
                        self.assertGreater(ownership(peer, KEY)[2], expiry)
                    finally:
                        finish.set()
                        result = await asyncio.wait_for(task, 5)
                    effects.assert_awaited_once()
                    self.assertTrue(result.ok)
                    self.assertEqual((await peer.load(KEY)).final_revision, before.revision + 1)
                    self.assertEqual(ownership(peer, KEY)[:2], (None, fence))
