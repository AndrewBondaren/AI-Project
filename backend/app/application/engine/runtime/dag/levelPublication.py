"""Normalize completed tasks and synchronously publish the level at its barrier."""

import asyncio
from collections.abc import Callable, Sequence
from typing import cast

from pydantic import BaseModel

from app.application.engine.diagnostics.executionEvents import ExecutionEvents
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.application.engine.runtime.dag.executionLevelSnapshot import ExecutionLevelSnapshot, python_level_decision
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.dag.executionTrace import ExecutionTrace
from app.application.engine.runtime.execution.nodeOutcome import NodeOutcome
from app.dataModel.engine.dag.diagnostics import (
    CancellationReason, CancellationSource, ExecutionDiagnostic, ExecutionEventCode, ExecutionSeverity,
)
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.executionPhase import PythonExecutionPhase
from app.dataModel.engine.dag.identity import ExecutionIdentity
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from app.dataModel.engine.dag.records import OutputRecord


def publish(plan: ExecutionPlan, state: ExecutionState, events: ExecutionEvents, phase: PythonExecutionPhase,
            pass_number: int, level: int, started_at: float, cancel_requested_at: float | None,
            identities: tuple[ExecutionIdentity, ...], views: tuple[PublishedDAGReadView, ...],
            reused: tuple[ExecutionIdentity, ...], results: Sequence[object],
            clock: Callable[[], float]) -> ExecutionLevelSnapshot:
    outcomes = tuple(
        _normalize(clock, result, identity, view, phase, pass_number, level, started_at)
        for result, identity, view in zip(results, identities, views, strict=True)
    )
    # No await in publication or metadata updates: peers only become
    # visible after all tasks have finished and their outcomes are known.
    committed: list[NodeOutcome[BaseModel, NodeError]] = []
    saved: list[ExecutionIdentity] = []
    for outcome, view in zip(outcomes, views, strict=True):
        registration = plan.registrations[outcome.identity.node_id]
        try:
            if outcome.output is not None:
                state.catalog.publish(OutputRecord[BaseModel](
                    identity=outcome.identity, contract_id=registration.contract.contract_id,
                    contract_version=registration.contract.version, output=outcome.output,
                    reads=outcome.reads, domain_reads=outcome.domain_reads,
                ))
                saved.append(outcome.identity)
            elif outcome.error is not None:
                state.catalog.close_error(outcome.identity, outcome.error, registration.contract)
            else:
                state.catalog.close_attempt(outcome.identity)
        except Exception as error:
            outcome = _failure(clock, outcome.identity, view, phase, pass_number, level, started_at,
                               NodeStatus.FAILED, f"publication: {type(error).__name__}")
            state.catalog.close_attempt(outcome.identity)
        committed.append(outcome)
    traces = tuple(ExecutionTrace.from_outcome(outcome) for outcome in committed)
    decision = python_level_decision(traces, cancel_requested_at)
    snapshot = ExecutionLevelSnapshot(
        phase, pass_number, level, decision, traces,
        tuple(saved), reused, cancel_requested_at, clock(),
    )
    state.finish_level(snapshot)
    events.finished(snapshot, {outcome.identity.node_id: type(outcome.error) for outcome in committed if outcome.error is not None})
    return snapshot


def _normalize(
    clock: Callable[[], float], result: object, identity: ExecutionIdentity, view: PublishedDAGReadView,
    phase: PythonExecutionPhase, pass_number: int, level: int, started_at: float,
) -> NodeOutcome[BaseModel, NodeError]:
    result_name = type(result).__name__
    if isinstance(result, NodeOutcome) and result.identity == identity:
        # Only the private bound runner tasks supply successful outcomes;
        # catalog commit additionally checks actual classes/contracts.
        admitted = cast(NodeOutcome[BaseModel, NodeError], result)
        try:
            admitted.__post_init__()
            return admitted
        except (TypeError, ValueError):
            pass
    status = NodeStatus.CANCELLED if isinstance(result, asyncio.CancelledError) else NodeStatus.FAILED
    return _failure(clock, identity, view, phase, pass_number, level, started_at, status, result_name)


def _failure(
    clock: Callable[[], float], identity: ExecutionIdentity, view: PublishedDAGReadView, phase: PythonExecutionPhase,
    pass_number: int, level: int, started_at: float, status: NodeStatus, message: str,
) -> NodeOutcome[BaseModel, NodeError]:
    completed_at = clock()
    cancelled = status == NodeStatus.CANCELLED
    diagnostic = ExecutionDiagnostic(
        identity=identity, pass_number=pass_number, phase=phase, level=level, timestamp=completed_at,
        code=ExecutionEventCode.CANCEL_OBSERVED if cancelled else ExecutionEventCode.NODE_FINISHED,
        severity=ExecutionSeverity.INFO if cancelled else ExecutionSeverity.ERROR, status=status, message=message,
        reads=view.dependency_reads, completed_at=completed_at,
        cancel_source=CancellationSource.UNKNOWN if cancelled else None,
        cancel_reason=CancellationReason.UNKNOWN if cancelled else None,
        cancel_observed_at=completed_at if cancelled else None,
    )
    return NodeOutcome[BaseModel, NodeError](
        identity=identity, status=status, started_at=started_at, completed_at=completed_at,
        reads=view.dependency_reads, domain_reads=view.domain_reads, diagnostics=(diagnostic,),
    )
