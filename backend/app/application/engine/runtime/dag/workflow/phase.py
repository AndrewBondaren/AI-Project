"""Coordinate a workflow phase and keep its claim alive through catalog publication."""

from collections.abc import Callable
from typing import TYPE_CHECKING

from app.ids import runtime_uid
from app.application.engine.contracts.invocation.executionStore import OwnershipConflict
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.dag.workflow.admission import active
from app.application.engine.runtime.dag.workflow.dependencies import prior_outputs
from app.application.engine.runtime.dag.workflow.publication import publish_levels
from app.application.engine.runtime.dag.workflow.scheduler import StartAttempt, schedule
from app.application.engine.runtime.dag.workflow.scheduling.barrier import PhaseSchedule
from app.application.engine.runtime.execution.nodeOutcome import LevelDecision
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.executionLease import ExecutionLease
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.ownedExecution import OwnedExecution
from app.dataModel.engine.dag.executionPhase import PythonExecutionPhase
from app.dataModel.engine.dag.identity import NodeId, PlanRevision

if TYPE_CHECKING:
    from app.application.engine.runtime.dag.dagExecutor import DAGExecutor


async def run(executor: "DAGExecutor", plan: ExecutionPlan, state: ExecutionState, phase: PythonExecutionPhase,
              revision: PlanRevision, pass_number: int, levels: tuple[tuple[NodeId, ...], ...],
              durable: OwnedExecution | None, start: StartAttempt, clock: Callable[[], float],
              scheduling: PhaseSchedule) -> LevelDecision:
    root, options = plan.invocation_root, executor.invocation_options
    if root is None or options is None:
        raise ValueError("invocation plan requires execution options")
    earlier = prior_outputs(state, plan, root)
    live: list[tuple[InvocationCoordinator, ExecutionLease]] = []
    try:
        if durable is None:
            await executor.run_invocation(plan, state.catalog.execution_id, root, revision, options.store,
                                          owner=runtime_uid(), workers=options.workers,
                                          invocation_limit=options.invocation_limit, lease_seconds=options.lease_seconds,
                                          prior_outputs=earlier, identity_required=options.identity_required,
                                          _coordinator_out=live, _phase=scheduling)
            (coordinator, lease), = live
            graph = coordinator.graph
            if options.identity_required:
                await options.store.load_claimed(lease.claim)
            else:
                saved = await options.store.load(state.catalog.execution_id)
                graph = CheckpointCodec.decode(saved.blob, plan)
                if await options.store.load_claimed(lease.claim) != saved:
                    raise OwnershipConflict(state.catalog.execution_id)
        else:
            graph = durable.graph
            coordinator = active(plan, durable, options)
            coordinator.bind_published(earlier)
            await schedule(coordinator, durable, options.workers, start, clock, scheduling)
            await durable.store.load_claimed(durable.claim)
        if graph.waiting_for_input and scheduling.cancelled_at is None:
            return LevelDecision.WAIT_INPUT
        return publish_levels(state, coordinator, graph, phase, revision, pass_number, levels, clock, scheduling)
    finally:
        if live:
            (coordinator, lease), = live
            coordinator.clear_live()
            await lease.close()
