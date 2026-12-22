"""ExecutionInteraction owns acceptance. ExecutionRecovery owns the resumed continuation."""

import asyncio
import unittest
from itertools import product
from unittest.mock import patch

from app.application.engine.contracts.invocation.executionStore import Checkpoint, OwnershipConflict, RestoreFailure
from app.application.engine.contracts.invocation.inputWait import InputConflict, ResumeInput, Waiting
from app.application.engine.runtime.invocations.sessionFrame import SessionFrame
from app.dataModel.engine.dag.identity import DomainRevision, WaitId
from app.dataModel.engine.dag.invocations.inputWait import InputReceipt
from app.dataModel.engine.dag.invocations.record import InvocationStatus
from tests.dag_typing.invocations import test_world_calls as f
from tests.dag_typing.invocations.lifecycle_stores import Store, execution_stores, ownership, timed_stores
from tests.dag_typing.invocations.test_input_wait import Ask, CHOICE, KEY, OPTIONS, Session


def reply(value: int) -> ResumeInput[f.Count]:
    return ResumeInput[f.Count](wait_id=WaitId("pick"), request_id=f"reply-{value}",
                                expected_revision=3, payload=f.Count(value=value))


def engine(store: Store):
    return f.runtime(store=store, counter=Ask, counter_wait=CHOICE, interaction=Session("a"), lease_seconds=1)


async def deliver(store: Store, request: ResumeInput[f.Count], split: bool, *, confirmed: DomainRevision | None = None):
    if split:
        receipt = await engine(store).accept_input(KEY, request)
        result = await engine(store).resume(KEY, max_passes=1, options=OPTIONS,
                                            confirmed_domain_revisions={"probe": confirmed} if confirmed else None)
        return receipt, result.data
    assert confirmed is None
    delivery = await engine(store).resume_input(KEY, request, max_passes=1, options=OPTIONS)
    return delivery.receipt, delivery.result.data


class InputLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def start_wait(self, store: Store) -> Checkpoint:
        result = await engine(store).run(KEY, f.TaskType.INTENT_DETECTION, max_passes=1, options=OPTIONS)
        self.assertIsInstance(result, Waiting)
        self.assertEqual([item.wait_id for item in result.pending], [WaitId("pick")])
        return await store.load(KEY)

    def assert_accepted(self, saved: Checkpoint, request: ResumeInput[f.Count]) -> InputReceipt:
        accepted = saved.checked_graph().waits[request.wait_id].accepted
        self.assertIsNotNone(accepted)
        self.assertEqual(f.Count.model_validate_json(accepted.payload), request.payload)
        receipt = InputReceipt(wait_id=request.wait_id, request_id=request.request_id, revision=4)
        self.assertEqual(accepted.receipt, receipt)
        return receipt

    async def assert_competitor_blocked(self, peer: Store, clock: list[float]) -> None:
        saved = await peer.load(KEY)
        owner, fence, until = ownership(peer, KEY)
        self.assertIsNotNone(owner)
        self.assertGreater(until, clock[0])
        with self.assertRaises(OwnershipConflict):
            await engine(peer).accept_input(KEY, reply(9))
        with self.assertRaises(OwnershipConflict):
            await engine(peer).resume(KEY, max_passes=1, options=OPTIONS)
        self.assertEqual(await peer.load(KEY), saved)
        self.assertEqual(ownership(peer, KEY), (owner, fence, until))

    async def test_takeover_on_either_side_of_receipt_commit(self):
        for sqlite, split, committed in product((False, True), repeat=3):
            with self.subTest(sqlite=sqlite, split=split, committed=committed), execution_stores(sqlite) as stores:
                store, peer, clock = stores
                initial = await self.start_wait(store)
                checkpoint = store.checkpoint
                winner = reply(7 if committed else 9)
                completed = []

                async def intercept(claim, revision, status, blob):
                    if committed:
                        next_revision = await checkpoint(claim, revision, status, blob)
                    visible = await peer.load(KEY)
                    if committed:
                        self.assertEqual(visible.revision, initial.revision + 1)
                        self.assert_accepted(visible, winner)
                    else:
                        self.assertEqual(visible, initial)
                    await self.assert_competitor_blocked(peer, clock)
                    clock[0] += 2
                    # The in-memory peer uses the same store object as the interrupted writer.
                    with patch.object(store, "checkpoint", checkpoint):
                        receipt, result = await deliver(peer, winner, split)
                    saved = await peer.load(KEY)
                    self.assertEqual(receipt, self.assert_accepted(saved, winner))
                    self.assertEqual(result, f.Text(text=f"count={winner.payload.value}"))
                    self.assertIsNone(ownership(peer, KEY)[0])
                    self.assertGreater(ownership(peer, KEY)[1], claim.fence)
                    completed.append((saved, ownership(peer, KEY)))
                    if committed:
                        return next_revision
                    return await checkpoint(claim, revision, status, blob)

                with patch.object(store, "checkpoint", intercept), patch.object(
                    f.PipelineHooks, "apply_effects", autospec=True,
                ) as effects, patch.object(Ask, "resume", autospec=True, side_effect=Ask.resume) as continuation:
                    with self.assertRaises(OwnershipConflict):
                        await deliver(store, reply(7), split)
                    self.assertEqual(completed, [(await store.load(KEY), ownership(store, KEY))])
                    continuation.assert_awaited_once()
                    effects.assert_awaited_once()
                    with self.assertRaises(InputConflict):
                        await engine(store).accept_input(KEY, reply(9 if committed else 7))

    async def test_restart_after_saved_continuation_across_publication(self):
        routes = ((False, False, None), (True, False, None), (True, True, DomainRevision("v1")))
        await self.check_restart(routes)

    async def test_stale_domain_read_after_input_requires_recalculation(self):
        routes = ((False, True, None), (True, True, DomainRevision("v2")))
        await self.check_restart(routes)

    async def test_changed_preparation_cannot_reassign_an_accepted_answer(self):
        class Question(f.Payload):
            topic: str = "original"

        for sqlite in (False, True):
            with (self.subTest(sqlite=sqlite), execution_stores(sqlite) as (store, peer, _),
                  patch.object(f, "Payload", Question), patch.object(f, "COUNT", f.target("count", Question, f.Count))):
                topic = "original"
                request = reply(7)
                checkpoint = store.checkpoint

                async def prepare(node, view):
                    view.record_domain_read("probe", DomainRevision(topic))
                    return Question(topic=topic)

                async def interrupt(claim, revision, status, blob):
                    result = await checkpoint(claim, revision, status, blob)
                    if status == InvocationStatus.SUCCEEDED:
                        raise f.Crash
                    return result

                with (patch.object(f.Pipeline, "prepare_input", prepare),
                      patch.object(Ask, "resume", autospec=True, side_effect=Ask.resume) as continuation,
                      patch.object(f.PipelineHooks, "apply_effects", autospec=True) as effects):
                    await self.start_wait(store)
                    with patch.object(store, "checkpoint", interrupt), self.assertRaises(f.Crash):
                        await deliver(store, request, False)
                    saved = await peer.load(KEY)
                    self.assert_accepted(saved, request)
                    topic = "different"
                    with self.assertRaisesRegex(RestoreFailure, "accepted input"):
                        await engine(peer).resume(KEY, max_passes=1, options=OPTIONS)
                    self.assertEqual(await store.load(KEY), saved)
                    continuation.assert_awaited_once()
                    effects.assert_not_awaited()
                    self.assertIsNone(ownership(peer, KEY)[0])

    async def check_restart(self, routes):
        for sqlite, published, (split, read_domain, confirmed) in product((False, True), (False, True), routes):
            with (self.subTest(sqlite=sqlite, split=split, published=published, confirmed=confirmed),
                  execution_stores(sqlite) as stores):
                store, peer, clock = stores
                request = reply(7)
                checkpoint = store.checkpoint
                release = store.release
                crashed = False
                prepared = []
                revision = DomainRevision("v1")

                async def prepare(node, view):
                    prepared.append(revision)
                    if read_domain:
                        view.record_domain_read("probe", revision)
                    return f.Payload()

                async def release_if_alive(claim):
                    if not crashed:
                        await release(claim)

                async def interrupt(claim, revision, status, blob):
                    nonlocal crashed
                    saved_revision = await checkpoint(claim, revision, status, blob)
                    if status == InvocationStatus.SUCCEEDED:
                        graph = f.InvocationGraph.model_validate_json(blob)
                        frame = SessionFrame.model_validate_json(graph.session)
                        if bool(frame.values) == published:
                            crashed = True
                            raise f.Crash()
                    return saved_revision

                with (patch.object(f.Pipeline, "prepare_input", prepare),
                      patch.object(Ask, "resume", autospec=True, side_effect=Ask.resume) as continuation,
                      patch.object(f.PipelineHooks, "apply_effects", autospec=True) as effects):
                    await self.start_wait(store)
                    with (patch.object(store, "checkpoint", interrupt), patch.object(store, "release", release_if_alive),
                          self.assertRaises(f.Crash)):
                        await deliver(store, request, split, confirmed=revision if read_domain and split else None)
                    await self.assert_competitor_blocked(peer, clock)
                    clock[0] += 2
                    saved = await peer.load(KEY)
                    receipt = self.assert_accepted(saved, request)
                    graph = saved.checked_graph()
                    self.assertIsNone(graph.response)
                    if read_domain:
                        self.assertEqual([item.revision for item in graph.records[graph.root].domain_reads], [revision])
                    effects.assert_not_awaited()
                    continuation.assert_awaited_once()
                    self.assertEqual(prepared, [revision])
                    stale = read_domain and confirmed != revision
                    revision = DomainRevision("v2") if stale else revision
                    delivery = await deliver(peer, request, split, confirmed=confirmed)
                    self.assertEqual(delivery, (receipt, f.Text(text="count=7")))
                    continuation.assert_awaited_once()
                    effects.assert_awaited_once()
                    final = await peer.load(KEY)
                    self.assertEqual(self.assert_accepted(final, request), receipt)
                    restored = final.checked_graph()
                    self.assertEqual(graph.waits, restored.waits)
                    self.assertEqual(graph.records.keys(), restored.records.keys())
                    for key, original in graph.records.items():
                        current = restored.records[key]
                        if key != graph.root or not stale:
                            self.assertEqual(current, original)
                            continue
                        self.assertEqual(current.step_index, original.step_index)
                        self.assertEqual(current.continuation, original.continuation)
                        self.assertEqual(current.attempt_counter, original.attempt_counter + 1)
                        self.assertEqual([item.revision for item in current.domain_reads], [revision])
                    self.assertIsNone(ownership(peer, KEY)[0])
                    self.assertEqual(prepared, ["v1", "v2"] if stale else ["v1"])

    async def test_one_renewal_per_interval_during_accepted_input(self):
        for sqlite, split in product((False, True), repeat=2):
            with self.subTest(sqlite=sqlite, split=split), timed_stores(sqlite, seconds=0.4) as (store, peer, tick):
                await self.start_wait(store)
                entered, finish = asyncio.Event(), asyncio.Event()
                resume = Ask.resume

                async def pause(node, state, event):
                    entered.set()
                    await finish.wait()
                    return await resume(node, state, event)

                with (patch.object(Ask, "resume", pause), patch.object(store, "renew", wraps=store.renew) as renew,
                      patch.object(f.PipelineHooks, "apply_effects", autospec=True) as effects):
                    task = asyncio.create_task(deliver(store, reply(7), split))
                    try:
                        await asyncio.wait_for(entered.wait(), 5)
                        saved = await peer.load(KEY)
                        receipt = self.assert_accepted(saved, reply(7))
                        claim = renew.await_args.args[0]
                        self.assertEqual(ownership(peer, KEY)[:2], (claim.owner_id, claim.fence))
                        renew.reset_mock()
                        await tick()
                        periodic = [call.args[0] for call in renew.await_args_list]
                        self.assertEqual(await peer.load(KEY), saved)
                        with self.assertRaises(OwnershipConflict):
                            await engine(peer).accept_input(KEY, reply(9))
                    finally:
                        finish.set()
                        delivered = await asyncio.wait_for(task, 5)
                    self.assertEqual(delivered, (receipt, f.Text(text="count=7")))
                    self.assertEqual(ownership(peer, KEY)[:2], (None, claim.fence))
                    effects.assert_awaited_once()
                    self.assertEqual(periodic, [claim])

    async def test_input_cancellation_keeps_owner_through_cleanup(self):
        for sqlite, split in product((False, True), repeat=2):
            with self.subTest(sqlite=sqlite, split=split), execution_stores(sqlite) as stores:
                store, peer, clock = stores
                await self.start_wait(store)
                entered, draining, finish, renewed = (asyncio.Event() for _ in range(4))
                calls = []
                renew = store.renew

                async def hold(node, state, event):
                    calls.append(event.get(CHOICE))
                    if entered.is_set():
                        return f.Complete(event.get(CHOICE))
                    entered.set()
                    try:
                        await asyncio.Future()
                    finally:
                        draining.set()
                        await finish.wait()

                async def record_renew(claim, seconds):
                    await renew(claim, seconds)
                    if draining.is_set() and not finish.is_set():
                        renewed.set()

                with patch.object(store, "renew", record_renew), patch.object(Ask, "resume", hold), patch.object(
                    f.PipelineHooks, "apply_effects", autospec=True,
                ) as effects:
                    task = asyncio.create_task(deliver(store, reply(7), split))
                    try:
                        await asyncio.wait_for(entered.wait(), 5)
                        saved = await peer.load(KEY)
                        self.assert_accepted(saved, reply(7))
                        owner, fence, until = ownership(peer, KEY)
                        await self.assert_competitor_blocked(peer, clock)
                        task.cancel()
                        await asyncio.wait_for(draining.wait(), 5)
                        task.cancel()
                        clock[0] += 0.75
                        renewed.clear()
                        await asyncio.wait_for(renewed.wait(), 5)
                        clock[0] += 0.5
                        self.assertGreater(clock[0], until)
                        self.assertEqual(ownership(peer, KEY)[:2], (owner, fence))
                        self.assertEqual(await peer.load(KEY), saved)
                        await self.assert_competitor_blocked(peer, clock)
                        finish.set()
                        with self.assertRaises(asyncio.CancelledError):
                            await asyncio.wait_for(task, 5)
                    finally:
                        finish.set()
                        if not task.done():
                            task.cancel()
                        await asyncio.gather(task, return_exceptions=True)
                    self.assertEqual(calls, [f.Count(value=7)])
                    effects.assert_not_awaited()
                    self.assertEqual(ownership(peer, KEY)[:2], (None, fence))
                    self.assert_accepted(await peer.load(KEY), reply(7))
