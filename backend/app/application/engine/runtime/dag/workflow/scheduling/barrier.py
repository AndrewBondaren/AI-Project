"""Restrict root dispatch to the first unfinished Python level."""

from collections.abc import Mapping
from dataclasses import dataclass

from app.application.engine.runtime.dag.executionLevelSnapshot import decide_python_level
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.execution.nodeOutcome import LevelDecision
from app.dataModel.engine.dag.diagnostics import FIRST_LEVEL, CancellationRequest
from app.dataModel.engine.dag.identity import DomainRevision, NodeId
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationStatus
from app.dataModel.engine.dag.nodeStatus import NodeStatus


def terminal_status(record: InvocationRecord) -> NodeStatus:
    if record.status == InvocationStatus.SUCCEEDED:
        return NodeStatus.SUCCESS
    if record.gate_task is not None:
        return NodeStatus.GATED
    if record.status == InvocationStatus.CANCELLED:
        return NodeStatus.CANCELLED
    return NodeStatus.FAILED


@dataclass
class PhaseSchedule:
    rerun: frozenset[NodeId]
    cancellation: CancellationRequest | None
    nodes: frozenset[NodeId]
    confirmed: Mapping[str, DomainRevision] | None
    cancelled_level: int | None = None
    cancelled_at: float | None = None


@dataclass(frozen=True)
class Barrier:
    level: int
    nodes: tuple[NodeId, ...] | None

    def admits(self, graph: InvocationGraph, record: InvocationRecord) -> bool:
        return (self.nodes is None or record.plan_instance_id != graph.records[graph.root].plan_instance_id
                or record.node_id in self.nodes)


def current(graph: InvocationGraph, plan: ExecutionPlan) -> Barrier:
    root = graph.records[graph.root]
    if root.node_id != plan.invocation_root:
        return Barrier(FIRST_LEVEL, None)
    local = {r.node_id: r for r in graph.records.values() if r.plan_instance_id == root.plan_instance_id}
    levels = plan.post_llm_levels if any(root.node_id in group for group in plan.post_llm_levels) else plan.pre_llm_levels
    for index, nodes in enumerate(levels, FIRST_LEVEL):
        members = tuple(local[node] for node in nodes if node in local)
        if any(not r.status.is_terminal for r in members):
            return Barrier(index, nodes)
        statuses = {terminal_status(r) for r in members}
        if decide_python_level(statuses, sum(r.gate_task is not None for r in members), None) != LevelDecision.CONTINUE:
            return Barrier(index, ())
    return Barrier(FIRST_LEVEL, None)
