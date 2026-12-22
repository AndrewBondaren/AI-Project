"""Run selected invocation attempts within the execution's worker budget."""

import asyncio
from collections.abc import Callable, Coroutine

from app.application.engine import invocationTransitions
from app.application.engine.runtime.dag.workflow.scheduling.barrier import PhaseSchedule, current
from app.application.engine.runtime.dag.workflow.scheduling.reuse import invalidated
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.ownedExecution import OwnedExecution
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.dataModel.engine.dag.identity import ExecutionIdentity
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord


type StartAttempt = Callable[
    [InvocationCoordinator, OwnedExecution, InvocationRecord], Coroutine[object, object, StepEffect],
]


def has_pending_work(graph: InvocationGraph) -> bool:
    root = graph.records[graph.root]
    # A reused or failed root can still have independent work in this plan instance.
    return not root.status.is_terminal or any(
        item.plan_instance_id == root.plan_instance_id and not item.status.is_terminal
        for item in graph.records.values()
    )


type Attempts = dict[asyncio.Task[StepEffect], ExecutionIdentity]


async def _shield[T](pending: asyncio.Future[T]) -> T:
    while not pending.done():
        try:
            return await asyncio.shield(pending)
        except asyncio.CancelledError:
            continue
    return pending.result()


async def _drain(active: Attempts) -> None:
    for task in active:
        if not task.done():
            task.cancel()
    await _shield(asyncio.gather(*active, return_exceptions=True))


async def schedule(coordinator: InvocationCoordinator, owned: OwnedExecution, workers: int,
                   start: StartAttempt, clock: Callable[[], float], phase: PhaseSchedule | None = None) -> InvocationRecord:
    graph = coordinator.graph
    root = graph.records[graph.root]
    active: Attempts = {}
    if phase is not None:
        coordinator.reset_attempts(invalidated(graph, phase))
    barrier = current(graph, coordinator.plan)
    try:
        while has_pending_work(graph) or active:
            candidates = coordinator.ready(clock=clock)
            barrier = current(graph, coordinator.plan)
            if barrier.nodes == () and not active:
                break
            ready = tuple(r for r in candidates if barrier.admits(graph, r))[:workers - len(active)]
            if ready:
                for record in ready:
                    coordinator.begin(record)
                for record in ready:
                    active[asyncio.create_task(start(coordinator, owned, record))] = record.identity()
            if not active:
                pending = has_pending_work(graph)
                if pending and InputWaitCoordinator.waiting(graph, coordinator.plan).pending:
                    invocationTransitions.suspend(graph)
                    await owned.save()
                    if not graph.waiting_for_input:
                        continue  # A concurrent child cancellation opened a join during the save.
                    break
                if pending:
                    raise ValueError("invocation graph has no runnable step")
                await owned.save()
                break
            finished, _ = await asyncio.wait(active, timeout=owned.lease_seconds / 3,
                                             return_when=asyncio.FIRST_COMPLETED)
            if not finished:
                await owned.store.renew(owned.claim, owned.lease_seconds)
            for task in finished:
                identity = active.pop(task)
                coordinator.finish(graph.records[identity.invocation_id], identity, task.result())
                coordinator.ready(clock=clock)
                await owned.save()
    except asyncio.CancelledError:
        if phase is None:
            raise
        phase.cancelled_level = barrier.level
        request = phase.cancellation
        phase.cancelled_at = request.requested_at if request is not None and request.requested_at is not None else clock()
        await _drain(active)
        for task, identity in active.items():
            effect = StepEffect(cancelled=True) if task.cancelled() else task.result()
            coordinator.finish(graph.records[identity.invocation_id], identity, effect)
        active.clear()
        await _shield(asyncio.create_task(owned.save()))
    finally:
        if active:
            await _drain(active)
    return root
