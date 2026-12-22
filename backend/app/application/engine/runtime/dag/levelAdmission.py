"""Select reusable outputs and open attempts in declared order."""

from collections.abc import Collection, Mapping
from dataclasses import dataclass

from pydantic import BaseModel

from app.application.engine.contracts.pythonExecutor import PythonExecutor
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.application.engine.runtime.execution.nodeOutcome import LevelDecision
from app.dataModel.engine.dag.executionPhase import ExecutionPhase, PythonExecutionPhase, validate_python_phase
from app.dataModel.engine.dag.identity import DomainRevision, ExecutionIdentity, NodeId, PlanRevision


@dataclass(frozen=True)
class PythonPhase:
    levels: tuple[tuple[NodeId, ...], ...]
    workflow: bool
    nodes: frozenset[NodeId]


def admit_phase(plan: ExecutionPlan, state: ExecutionState, phase: PythonExecutionPhase, pass_number: int,
                executors: Mapping[type[PythonExecutor], PythonExecutor], rerun: Collection[NodeId]) -> PythonPhase | LevelDecision:
    validate_python_phase(phase)
    if set(rerun).difference(plan.nodes):
        raise KeyError("rerun contains nodes outside the plan")
    levels = plan.pre_llm_levels if phase == ExecutionPhase.PRE_LLM else plan.post_llm_levels
    nodes = tuple(node for level in levels for node in level)
    workflow = plan.invocation_root is not None and plan.invocation_root in nodes
    for node_id in nodes:
        registration = plan.registrations[node_id]
        state.catalog.validate_binding(node_id, registration.contract)
        node = plan.get(node_id, registration.contract).node
        if isinstance(node, ResumablePythonNode) and workflow and node.phase == phase:
            continue
        if not isinstance(node, PythonNode) or node.phase != phase:
            raise TypeError("Python phase contains an incompatible node")
        if registration.executor_cls is None or registration.executor_cls not in executors:
            raise KeyError(f"no executor supplied for '{node_id}'")
        if not isinstance(executors[registration.executor_cls], registration.executor_cls):
            raise TypeError(f"executor does not match binding '{node_id}'")
    if phase == ExecutionPhase.POST_LLM and state.decision != LevelDecision.CONTINUE:
        if not (state.decision == LevelDecision.CANCEL and state.levels
                and state.levels[-1].phase == phase and state.pass_number == pass_number):
            return state.decision
    return PythonPhase(levels, workflow, frozenset(nodes))


def invalidate(state: ExecutionState, phase: PythonPhase, rerun: Collection[NodeId],
               confirmed: Mapping[str, DomainRevision] | None) -> frozenset[NodeId]:
    selected = phase.nodes.intersection(rerun)
    if confirmed is not None:
        removed = state.catalog.invalidate_for_reuse(confirmed)
        selected = selected.union(item.node_id for item in removed if item.node_id in phase.nodes)
    if phase.workflow and selected:
        state.catalog.invalidate_outputs(selected)
    state.begin_level(())
    return selected


def python_node(plan: ExecutionPlan, node_id: NodeId) -> PythonNode[BaseModel, BaseModel, NodeError]:
    registration = plan.registrations[node_id]
    node = plan.get(node_id, registration.contract).node
    if not isinstance(node, PythonNode):
        raise TypeError("Python phase requires PythonNode")
    return node


def open_attempts(plan: ExecutionPlan, state: ExecutionState, revision: PlanRevision, pass_number: int,
                  node_ids: tuple[NodeId, ...], rerun: Collection[NodeId],
                  ) -> tuple[tuple[ExecutionIdentity, ...], tuple[ExecutionIdentity, ...]]:
    current = {identity.node_id: identity for identity in state.catalog.current_outputs}
    attempts: list[ExecutionIdentity] = []
    reused: list[ExecutionIdentity] = []
    for node_id in node_ids:
        node = python_node(plan, node_id)
        last_pass = state.last_pass(node_id)
        new_pass = pass_number > 0 and (last_pass is None or last_pass < pass_number)
        if node_id in current and node_id not in rerun and (not new_pass or node.skip_on_replan):
            reused.append(current[node_id])
        else:
            attempts.append(state.catalog.begin_attempt(node_id, revision))
    return tuple(attempts), tuple(reused)
