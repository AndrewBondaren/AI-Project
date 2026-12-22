from dataclasses import dataclass
from pydantic import BaseModel

from app.application.engine.contracts.invocation.nodeStep import Complete, NodeStep
from app.application.engine.runtime.execution.nodeOutcome import GateSignal, NodeOutcome
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from app.dataModel.engine.dag.diagnostics import ExecutionDiagnostic
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.records import DependencyRead, DomainReadEvidence


@dataclass(frozen=True)
class StepEffect:
    step: NodeStep[BaseModel, BaseModel] | None = None
    prepared: BaseModel | None = None
    error: NodeError | None = None
    cancelled: bool = False
    diagnostics: tuple[ExecutionDiagnostic, ...] = ()
    gate: GateSignal | None = None
    reads: tuple[DependencyRead, ...] = ()
    domain_reads: tuple[DomainReadEvidence, ...] = ()

    @classmethod
    def from_outcome(cls, outcome: NodeOutcome[BaseModel, NodeError], prepared: BaseModel | None) -> "StepEffect":
        return cls(step=Complete(outcome.output) if outcome.output is not None else None,
                   prepared=prepared, error=outcome.error, gate=outcome.gate,
                   diagnostics=outcome.diagnostics, cancelled=outcome.status == NodeStatus.CANCELLED,
                   reads=outcome.reads, domain_reads=outcome.domain_reads)
