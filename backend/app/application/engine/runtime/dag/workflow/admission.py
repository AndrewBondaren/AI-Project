"""Admit the coordinator for a claimed execution and manage direct claims."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import (
    Checkpoint, CheckpointChanged, OwnershipConflict, RestoreFailure,
)
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.workflow.scheduler import has_pending_work
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.executionLease import ExecutionLease
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.ownedExecution import OwnedExecution
from app.application.engine.runtime.invocations.recovery.restoredOutputs import validate_outputs
from app.dataModel.engine.dag.identity import ExecutionId, NodeId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationGraph
from app.dataModel.engine.dag.records import OutputRecord


def _require_route(graph: InvocationGraph, options: InvocationOptions, live: InvocationCoordinator | None,
                   *, publishing: bool) -> None:
    if graph.identity_required != options.identity_required:
        raise RestoreFailure("identity policy differs from checkpoint")
    if graph.identity_required and live is None:
        if has_pending_work(graph):
            raise RestoreFailure("identity-required invocation cannot resume from checkpoint")
        if publishing:
            raise RestoreFailure("restored terminal cannot publish as a live identity route")


def active(plan: ExecutionPlan, durable: OwnedExecution, options: InvocationOptions) -> InvocationCoordinator:
    graph = durable.graph
    _require_route(graph, options, durable.live_coordinator, publishing=True)
    if durable.live_coordinator is not None:
        graph.require_capacity(options.invocation_limit)
        return durable.live_coordinator
    return InvocationCoordinator(plan, graph, options.invocation_limit, options.interaction)


@asynccontextmanager
async def claimed(
    plan: ExecutionPlan, execution_id: ExecutionId, root: NodeId, revision: PlanRevision,
    options: InvocationOptions, owner: str, input: BaseModel | None,
    handoff: list[tuple[InvocationCoordinator, ExecutionLease]] | None,
    prior_outputs: tuple[OutputRecord[BaseModel], ...],
) -> AsyncGenerator[tuple[InvocationCoordinator, OwnedExecution]]:
    store, lease_seconds = options.store, options.lease_seconds
    invocation_limit, identity_required = options.invocation_limit, options.identity_required
    # Direct callers supply a separate root. Check it before create or claim.
    plan.require_standard(root)
    initial: InvocationCoordinator | None = None
    try:
        before = await store.load(execution_id)
    except KeyError:
        initial = InvocationCoordinator.create(plan, execution_id, revision, root, invocation_limit, input,
                                               identity_required)
        await store.create(execution_id, CheckpointCodec.encode(initial.graph))
        before = await store.load(execution_id)

    def admit(saved: Checkpoint) -> InvocationGraph:
        if saved.stop_intent is not None:
            raise OwnershipConflict("execution is stopping")
        graph = CheckpointCodec.decode(saved.blob, plan)
        graph.require_capacity(invocation_limit)
        _require_route(graph, options, initial, publishing=handoff is not None)
        if identity_required and initial is not None:
            if saved.revision != 0 or CheckpointCodec.encode(initial.graph) != saved.blob:
                raise RestoreFailure("identity-required invocation changed before claim")
        if (graph.execution_id, graph.revision, graph.records[graph.root].node_id) != (execution_id, revision, root):
            raise RestoreFailure("checkpoint does not match execution plan")
        if input is not None and graph.records[graph.root].input != InvocationCoordinator.encode(
            input, plan.registrations[root].contract.input_type,
        ):
            raise RestoreFailure("execution already exists with different input")
        return graph

    while True:
        graph = admit(before)
        try:
            claim = await store.claim(execution_id, owner, lease_seconds, expected=before)
            break
        except CheckpointChanged:
            before = await store.load(execution_id)
    lease = ExecutionLease(options, claim)
    handed_off = False
    coordinator: InvocationCoordinator | None = None
    try:
        saved = await store.load_claimed(claim)
        if saved != before:
            graph = admit(saved)
        coordinator = initial if identity_required and initial is not None else InvocationCoordinator(plan, graph, invocation_limit)
        coordinator.graph = graph
        with coordinator.stage_bindings(prior_outputs):
            await validate_outputs(graph, plan)
        yield coordinator, OwnedExecution(store, claim, saved.revision, graph, lease_seconds)
        if handoff is not None:
            handoff.append((coordinator, lease))
            handed_off = True
    finally:
        if not handed_off:
            if coordinator is not None:
                coordinator.clear_live()
            await lease.close()
