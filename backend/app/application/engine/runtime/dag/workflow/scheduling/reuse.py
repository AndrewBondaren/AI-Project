"""Select the root invocations whose saved results cannot be reused."""

from collections.abc import Mapping

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.application.engine.runtime.dag.context.resultInvalidation import ResultInvalidation
from app.application.engine.runtime.dag.workflow.scheduling.barrier import PhaseSchedule
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.ownedExecution import OwnedExecution
from app.application.engine.runtime.invocations.valueProjection import project
from app.dataModel.engine.dag.identity import DomainRevision, InvocationId, NodeId
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationSlot, InvocationStatus


def invalidated(graph: InvocationGraph, phase: PhaseSchedule) -> set[InvocationId]:
    return pending_reuse(graph, phase.nodes, phase.rerun, phase.confirmed)


def pending_reuse(graph: InvocationGraph, nodes: frozenset[NodeId], selected: frozenset[NodeId],
                  confirmed: Mapping[str, DomainRevision] | None) -> set[InvocationId]:
    instance = graph.records[graph.root].plan_instance_id
    if confirmed is not None:
        # A fresh catalog may not yet contain the restored producers.
        evidence = {r.node_id: r.domain_reads for r in graph.records.values()
                    if r.plan_instance_id == instance and r.node_id in nodes
                    and r.status == InvocationStatus.SUCCEEDED}
        selected = selected.union(ResultInvalidation.unconfirmed_domains(evidence, confirmed))
    if not selected:
        return set()
    reusable = {r.invocation_id for r in graph.records.values() if r.node_id not in selected}
    pending = graph.invalidated(instance, reusable)
    if any(graph.records[key].status in (InvocationStatus.WAITING_INPUT, InvocationStatus.WAITING_CALLS,
                                         InvocationStatus.RUNNING) or
           (graph.records[key].status == InvocationStatus.READY and graph.records[key].continuation is not None)
           for key in pending):
        raise RestoreFailure("cannot rerun an active invocation")
    return pending


def _answered_callers(graph: InvocationGraph) -> set[InvocationId]:
    callers: set[InvocationId] = set()
    for wait in graph.waits.values():
        if wait.accepted is None:
            continue
        key: InvocationId | None = wait.invocation_id
        while key is not None and key not in callers:
            callers.add(key)
            key = graph.records[key].caller_invocation_id
    return callers


async def reset_for_resume(owner: InvocationCoordinator, durable: OwnedExecution, pending: set[InvocationId]) -> None:
    """Recheck the preparation of a completed interaction without consuming its answer twice."""
    if not pending:
        return
    graph = owner.graph
    refreshed: dict[InvocationId, PublishedDAGReadView] = {}
    for key in sorted(pending.intersection(_answered_callers(graph))):
        record = graph.records[key]
        node = owner.plan.nodes[record.node_id].node
        if (record.status != InvocationStatus.SUCCEEDED or not isinstance(node, ResumablePythonNode)
                or not pending.isdisjoint(record.dependency_bindings)):
            raise RestoreFailure("cannot rebind accepted input to a changed invocation")
        contract = owner.plan.registrations[record.node_id].contract
        previous = owner.payload(record, InvocationSlot.INPUT, contract.input_type)
        view = owner.view(record)
        await durable.store.load_claimed(durable.claim)
        prepared = await node.prepare_input(view)
        try:
            unchanged = project(prepared, contract.input_type) == project(previous, contract.input_type)
        except (TypeError, ValueError) as exc:
            raise RestoreFailure("invalid preparation for accepted input") from exc
        if not unchanged:
            raise RestoreFailure("changed preparation for accepted input")
        refreshed[key] = view
    if refreshed:
        await durable.store.load_claimed(durable.claim)
    for key, view in refreshed.items():
        owner.refresh_preparation(graph.records[key], view)
    owner.reset_attempts(pending.difference(refreshed))
