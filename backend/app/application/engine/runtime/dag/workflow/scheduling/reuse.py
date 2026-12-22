"""Select the root invocations whose saved results cannot be reused."""

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.dag.context.resultInvalidation import ResultInvalidation
from app.application.engine.runtime.dag.workflow.scheduling.barrier import PhaseSchedule
from app.dataModel.engine.dag.identity import InvocationId
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationStatus


def invalidated(graph: InvocationGraph, phase: PhaseSchedule) -> set[InvocationId]:
    instance = graph.records[graph.root].plan_instance_id
    selected = phase.rerun
    if phase.confirmed is not None:
        # A fresh catalog may not yet contain the restored producers.
        evidence = {r.node_id: r.domain_reads for r in graph.records.values()
                    if r.plan_instance_id == instance and r.node_id in phase.nodes
                    and r.status == InvocationStatus.SUCCEEDED}
        selected = selected.union(ResultInvalidation.unconfirmed_domains(evidence, phase.confirmed))
    if not selected:
        return set()
    reusable = {r.invocation_id for r in graph.records.values() if r.node_id not in selected}
    pending = graph.invalidated(instance, reusable)
    if any(graph.records[key].status in (InvocationStatus.WAITING_INPUT, InvocationStatus.WAITING_CALLS,
                                         InvocationStatus.RUNNING) for key in pending):
        raise RestoreFailure("cannot rerun an active invocation")
    return pending
