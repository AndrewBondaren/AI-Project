"""Barrier metadata and control signals, without Output/error payloads."""

from dataclasses import dataclass

from app.application.engine.runtime.dag.executionTrace import ExecutionTrace
from app.application.engine.runtime.execution.nodeOutcome import GateSignal, LevelDecision
from app.dataModel.engine.dag.diagnostics import ExecutionDiagnostic, Index, Timestamp
from app.dataModel.engine.dag.executionPhase import ExecutionPhase
from app.dataModel.engine.dag.identity import ExecutionIdentity
from app.dataModel.engine.dag.nodeStatus import NodeStatus


def python_level_decision(traces: tuple[ExecutionTrace, ...], cancel_requested_at: Timestamp | None) -> LevelDecision:
    return decide_python_level({trace.status for trace in traces}, sum(trace.gate is not None for trace in traces),
                               cancel_requested_at)


def conflicting_gates(gate_count: int) -> bool:
    return gate_count > 1


def decide_python_level(statuses: set[NodeStatus], gate_count: int, cancel_requested_at: Timestamp | None) -> LevelDecision:
    if cancel_requested_at is not None or NodeStatus.CANCELLED in statuses:
        return LevelDecision.CANCEL
    if NodeStatus.FAILED in statuses or conflicting_gates(gate_count):
        return LevelDecision.FAIL
    return LevelDecision.REPLAN if gate_count else LevelDecision.CONTINUE


@dataclass(frozen=True)
class ExecutionLevelSnapshot:
    phase: ExecutionPhase
    pass_number: Index
    level: Index
    decision: LevelDecision
    traces: tuple[ExecutionTrace, ...]
    saved_outputs: tuple[ExecutionIdentity, ...]
    reused_outputs: tuple[ExecutionIdentity, ...]
    cancel_requested_at: Timestamp | None
    completed_at: Timestamp

    @property
    def failure(self) -> ExecutionDiagnostic | None:
        return next((issue for trace in self.traces if trace.status == NodeStatus.FAILED
                     for issue in reversed(trace.diagnostics)
                     if issue.identity == trace.identity and issue.pass_number == self.pass_number
                     and issue.status == NodeStatus.FAILED), None)

    @property
    def gates(self) -> tuple[GateSignal, ...]:
        return tuple(trace.gate for trace in self.traces if trace.gate is not None)

    @property
    def gate_conflict(self) -> bool:
        return conflicting_gates(len(self.gates))

    @property
    def gate(self) -> GateSignal | None:
        return self.gates[0] if self.decision == LevelDecision.REPLAN else None
