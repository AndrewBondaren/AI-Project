"""Publish validated root outcomes into the current DAG catalog, in phase order."""

from collections.abc import Callable

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.dag.context.dagContext import DAGContext
from app.application.engine.runtime.dag.executionLevelSnapshot import ExecutionLevelSnapshot, python_level_decision
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.dag.executionTrace import ExecutionTrace
from app.application.engine.runtime.dag.workflow.scheduling.barrier import PhaseSchedule, terminal_status
from app.application.engine.runtime.execution.nodeOutcome import GateSignal, LevelDecision
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.protectedValues import error_variant
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.diagnostics import FIRST_LEVEL
from app.dataModel.engine.dag.executionPhase import PythonExecutionPhase
from app.dataModel.engine.dag.identity import ExecutionIdentity, NodeId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot, InvocationStatus
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from app.dataModel.engine.dag.records import OutputRecord


def _open_attempt(catalog: DAGContext, identity: ExecutionIdentity, revision: PlanRevision, count: int) -> None:
    if (catalog.execution_id != identity.execution_id or catalog.instance.bindings[identity.node_id] != identity.invocation_id
            or identity.plan_revision != revision or count >= identity.attempt):
        raise RestoreFailure("root catalog attempt differs from durable graph")
    attempt = catalog.begin_attempt(identity.node_id, revision)
    while attempt.attempt < identity.attempt:
        catalog.close_attempt(attempt)
        attempt = catalog.begin_attempt(identity.node_id, revision)


def _publish(catalog: DAGContext, coordinator: InvocationCoordinator,
             record: InvocationRecord, identity: ExecutionIdentity) -> None:
    contract = coordinator.plan.registrations[record.node_id].contract
    if record.status == InvocationStatus.SUCCEEDED:
        output = coordinator.payload(record, InvocationSlot.TERMINAL, contract.output_type)
        catalog.publish(OutputRecord[BaseModel](
            identity=identity, contract_id=contract.contract_id, contract_version=contract.version,
            output=output, reads=record.reads, domain_reads=record.domain_reads,
        ))
    elif record.error_index is None:
        catalog.close_attempt(identity)
    else:
        error_type = error_variant(contract.error_types, record.error_index)
        error = coordinator.payload(record, InvocationSlot.TERMINAL, error_type)
        catalog.close_error(identity, error, contract)


def publish_levels(state: ExecutionState, coordinator: InvocationCoordinator, graph: InvocationGraph,
                   phase: PythonExecutionPhase, revision: PlanRevision, pass_number: int,
                   levels: tuple[tuple[NodeId, ...], ...], clock: Callable[[], float],
                   schedule: PhaseSchedule) -> LevelDecision:
    prior = {item.invocation_id: item for item in state.catalog.current_outputs}
    counts = dict(state.catalog.attempt_counters)
    previous = {trace.identity: trace for trace in state.traces}
    for level, nodes in enumerate(levels, FIRST_LEVEL):
        traces: list[ExecutionTrace] = []
        published: list[ExecutionIdentity] = []
        reused: list[ExecutionIdentity] = []
        replayed: set[ExecutionIdentity] = set()
        started = clock()
        cancelled_at = schedule.cancelled_at if schedule.cancelled_level == level else None
        for node_id in nodes:
            record = graph.records[state.catalog.instance.bindings[node_id]]
            if cancelled_at is not None and not record.status.is_terminal:
                continue
            identity = record.identity()
            gate = GateSignal(TaskType(record.gate_task), record.gate_reason) if record.gate_task is not None else None
            status = terminal_status(record)
            if prior.get(identity.invocation_id) == identity:
                if status != NodeStatus.SUCCESS:
                    raise RestoreFailure("durable outcome conflicts with published success")
                reused.append(identity)
                continue
            count = counts.get(node_id, 0)
            replay = previous.get(identity)
            if count == identity.attempt and replay is not None and status != NodeStatus.SUCCESS:
                if (replay.status != status or replay.gate != gate or replay.diagnostics != record.diagnostics
                        or replay.reads != record.reads or replay.domain_reads != record.domain_reads):
                    raise RestoreFailure("durable outcome conflicts with closed attempt")
                traces.append(replay)
                replayed.add(identity)
                continue
            _open_attempt(state.catalog, identity, revision, count)
            _publish(state.catalog, coordinator, record, identity)
            if status == NodeStatus.SUCCESS:
                published.append(identity)
            traces.append(ExecutionTrace(identity, status, started, clock(), record.reads,
                                         record.domain_reads, record.diagnostics, gate))
        completed = tuple(traces)
        decision = python_level_decision(completed, cancelled_at)
        state.finish_level(ExecutionLevelSnapshot(phase, pass_number, level, decision, completed,
                                                  tuple(published), tuple(reused), cancelled_at, clock()),
                           replayed=frozenset(replayed))
        if decision != LevelDecision.CONTINUE:
            return decision
    return LevelDecision.CONTINUE
