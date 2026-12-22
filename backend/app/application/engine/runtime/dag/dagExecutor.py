"""Concurrent Python levels and synchronous barrier commit; no domain work."""

import asyncio
from collections.abc import Collection, Mapping, Callable
from time import time
from typing import cast

from pydantic import BaseModel

from app.application.engine.diagnostics.dagLog import emit as emit_diagnostic
from app.application.engine.diagnostics.executionEvents import ExecutionEvents
from app.application.engine.contracts.invocation.executionStore import ExecutionStore, OwnershipConflict
from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.dataModel.engine.dag.invocations.policy import DEFAULT_LEASE_SECONDS, IDENTITY_REQUIRED_BY_DEFAULT
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.runtime.invocations.executionLease import ExecutionLease
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.dag.workflow import admission, phase as workflow_phase, scheduler
from app.application.engine.runtime.dag.workflow.stepContext import AttemptInput, StepContext
from app.application.engine.runtime.dag.workflow.scheduling.barrier import PhaseSchedule
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.invocations.ownedExecution import OwnedExecution
from app.dataModel.engine.dag.invocations.record import InvocationRecord
from app.dataModel.engine.dag.identity import ExecutionId
from app.application.engine.contracts.pythonExecutor import PythonExecutor
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.dag import levelAdmission, levelPublication
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.application.engine.runtime.dag.executionLevelSnapshot import ExecutionLevelSnapshot
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan, LLMGroup
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.execution.nodeOutcome import LevelDecision, NodeOutcome
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.dag.llm.groupCoordinator import LLMGroupCoordinator
from app.application.engine.runtime.execution.llmAggregateExecutor import LLMAggregateExecutor
from app.application.engine.runtime.execution.llm.llmRequest import LLMExecutionOptions, LLMRequest
from app.dataModel.engine.dag.diagnostics import CancellationRequest, ExecutionDiagnostic, FIRST_LEVEL, Index
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.executionPhase import PythonExecutionPhase
from app.dataModel.engine.dag.identity import DomainRevision, ExecutionIdentity, NodeId, PlanRevision
from app.dataModel.engine.dag.records import OutputRecord


class _OwnedAggregate(LLMAggregateExecutor):
    """Admit each selected LLM group on its worker before preparing inputs."""

    def __init__(self, delegate: LLMAggregateExecutor, owned: OwnedExecution) -> None:
        self.delegate, self.owned = delegate, owned

    async def execute(
        self, plan: ExecutionPlan, group: LLMGroup, identities: tuple[ExecutionIdentity, ...],
        views: Mapping[NodeId, PublishedDAGReadView], request: LLMRequest, *,
        options: LLMExecutionOptions, pass_number: int = 0, level: int = FIRST_LEVEL,
    ) -> tuple[NodeOutcome[BaseModel, NodeError], ...]:
        await self.owned.save()
        return await self.delegate.execute(plan, group, identities, views, request, options=options,
                                           pass_number=pass_number, level=level)


class DAGExecutor:
    def __init__(
        self, runner: NodeRunner, executors: Mapping[type[PythonExecutor], PythonExecutor], *,
        invocation_options: InvocationOptions | None = None,
        clock: Callable[[], float] = time,
        emit: Callable[[ExecutionDiagnostic], None] = emit_diagnostic,
    ) -> None:
        self._invocations = invocation_options
        self._runner = runner
        self._executors = dict(executors)
        self._clock = clock
        self._emit = emit

    @property
    def invocation_options(self) -> InvocationOptions | None:
        return self._invocations

    async def run_invocation(
        self, plan: ExecutionPlan, execution_id: ExecutionId, root: NodeId, revision: PlanRevision,
        store: ExecutionStore, *, owner: str, workers: int, invocation_limit: int,
        input: BaseModel | None = None, lease_seconds: int = DEFAULT_LEASE_SECONDS,
        prior_outputs: tuple[OutputRecord[BaseModel], ...] = (),
        identity_required: bool = IDENTITY_REQUIRED_BY_DEFAULT,
        _coordinator_out: list[tuple[InvocationCoordinator, ExecutionLease]] | None = None,
        _phase: PhaseSchedule | None = None,
    ) -> InvocationRecord:
        options = InvocationOptions(store, workers, invocation_limit, lease_seconds, identity_required=identity_required)
        async with admission.claimed(plan, execution_id, root, revision, options, owner, input,
                                     _coordinator_out, prior_outputs) as active:
            coordinator, owned = active
            return await scheduler.schedule(coordinator, owned, workers, self._start_selected, self._clock, _phase)

    async def _start_selected(self, coordinator: InvocationCoordinator, owned: OwnedExecution,
                              record: InvocationRecord) -> StepEffect:
        # This CAS grants one start, ordered against the durable stop CAS even
        # when selection and execution happen under different owner generations.
        await owned.save()
        return await self._invocation_step(coordinator, record)

    async def _invocation_step(self, coordinator: InvocationCoordinator, record: InvocationRecord) -> StepEffect:
        plan = coordinator.plan
        node = plan.nodes[record.node_id].node
        reg = plan.registrations[record.node_id]
        contract = reg.contract
        level = plan.invocation_levels[record.node_id]
        context = StepContext(coordinator, record)
        attempt_input = AttemptInput(context)
        is_root = coordinator.in_root_plan(record)
        if isinstance(node, PythonNode) and reg.executor_cls is not None:
            outcome = await self._run_node(plan, context.view, record.identity(), coordinator.graph.pass_number,
                                           level, explicit_input=context.input, on_prepared=attempt_input.capture,
                                           apply_error_policy=is_root)
            return StepEffect.from_outcome(outcome, attempt_input.prepared)
        if isinstance(node, ResumablePythonNode) and contract.continuation is not None:
            resumable = cast(ResumablePythonNode[BaseModel, BaseModel, NodeError, BaseModel], node)
            state, event = context.resume(contract.continuation.state_type)
            return await self._runner.run_resumable(
                resumable, context.view, record.identity(), reg, context.input, state, event,
                coordinator.graph.pass_number, is_root, level=level,
                on_prepared=attempt_input.capture if coordinator.protected is not None else None,
            )
        raise TypeError("unsupported invocation binding")

    async def run_llm_phase(
        self, plan: ExecutionPlan, state: ExecutionState, plan_revision: PlanRevision,
        aggregate: LLMAggregateExecutor, request: LLMRequest, *, options: LLMExecutionOptions,
        pass_number: Index = 0, confirmed_domain_revisions: Mapping[str, DomainRevision] | None = None,
        rerun: Collection[NodeId] = (), cancellation: CancellationRequest | None = None, invalidate_reuse: bool = True,
        durable: OwnedExecution | None = None,
    ) -> LevelDecision:
        if durable is not None and plan.llm_groups:
            aggregate = _OwnedAggregate(aggregate, durable)
        return await LLMGroupCoordinator(aggregate, self._emit, clock=self._clock).run_phase(
            plan, state, plan_revision, request, options=options, pass_number=pass_number,
            confirmed_domain_revisions=confirmed_domain_revisions, rerun=rerun, cancellation=cancellation, invalidate_reuse=invalidate_reuse,
        )

    async def run_python_phase(
        self, plan: ExecutionPlan, state: ExecutionState, phase: PythonExecutionPhase,
        plan_revision: PlanRevision, *, pass_number: Index = 0,
        confirmed_domain_revisions: Mapping[str, DomainRevision] | None = None, rerun: Collection[NodeId] = (),
        cancellation: CancellationRequest | None = None,
        invalidate_reuse: bool = True, durable: OwnedExecution | None = None,
    ) -> LevelDecision:
        admitted = levelAdmission.admit_phase(plan, state, phase, pass_number, self._executors, rerun)
        if isinstance(admitted, LevelDecision):
            return admitted
        if cancellation is not None:
            cancellation = CancellationRequest.model_validate(cancellation)
        confirmed = dict(confirmed_domain_revisions or {}) if invalidate_reuse else None
        state.begin_phase(plan_revision, pass_number)
        try:
            selected = levelAdmission.invalidate(state, admitted, rerun, confirmed)
            if admitted.workflow:
                schedule = PhaseSchedule(selected, cancellation, admitted.nodes, confirmed)
                return await workflow_phase.run(self, plan, state, phase, plan_revision, pass_number, admitted.levels,
                                                durable, self._start_selected, self._clock, schedule)
            for level, node_ids in enumerate(admitted.levels, FIRST_LEVEL):
                snapshot = await self._run_level(plan, state, phase, plan_revision, pass_number, level, node_ids, rerun, cancellation, durable)
                if snapshot.decision != LevelDecision.CONTINUE:
                    return snapshot.decision
            return LevelDecision.CONTINUE
        finally:
            state.end_phase()

    async def _run_level(
        self, plan: ExecutionPlan, state: ExecutionState, phase: PythonExecutionPhase,
        revision: PlanRevision, pass_number: int, level: int, node_ids: tuple[NodeId, ...], rerun: Collection[NodeId],
        cancellation: CancellationRequest | None, durable: OwnedExecution | None = None,
    ) -> ExecutionLevelSnapshot:
        started_at = self._clock()
        identities, reused = levelAdmission.open_attempts(plan, state, revision, pass_number, node_ids, rerun)
        state.begin_level(identities)
        views = tuple(state.catalog.read_view(identity.node_id) for identity in identities)
        events = ExecutionEvents(phase, revision, pass_number, level, started_at,
                                 {view.consumer: view.requirements for view in views}, self._emit, self._clock, cancellation)
        async def start_node(view: PublishedDAGReadView, identity: ExecutionIdentity) -> NodeOutcome[BaseModel, NodeError]:
            if durable is not None:
                await durable.save()
            events.started(identity)
            return await self._run_node(plan, view, identity, pass_number, level)

        tasks = tuple(asyncio.create_task(start_node(view, identity))
                      for identity, view in zip(identities, views, strict=True))
        group = asyncio.gather(*tasks, return_exceptions=True)
        cancel_requested_at: float | None = None
        try:
            results = await asyncio.shield(group)
        except asyncio.CancelledError:
            cancel_requested_at = cancellation.requested_at if cancellation is not None and cancellation.requested_at is not None else self._clock()
            events.cancel_requested(identities, views, reused, cancel_requested_at)
            for task in tasks:
                if not task.done():
                    task.cancel()
            while True:
                try:
                    results = await asyncio.shield(group)
                    break
                except asyncio.CancelledError:
                    # A repeated parent request must not cancel child cleanup.
                    pass
        for result in results:
            if isinstance(result, OwnershipConflict):
                raise result
        return levelPublication.publish(plan, state, events, phase, pass_number, level, started_at,
                                        cancel_requested_at, identities, views, reused, results, self._clock)

    async def _run_node(
        self, plan: ExecutionPlan, view: PublishedDAGReadView, identity: ExecutionIdentity, pass_number: int, level: int,
        *, explicit_input: BaseModel | None = None, apply_error_policy: bool = True,
        on_prepared: Callable[[BaseModel], None] | None = None,
    ) -> NodeOutcome[BaseModel, NodeError]:
        registration = plan.registrations[identity.node_id]
        if registration.executor_cls is None:
            raise TypeError("Python binding has no executor")
        return await self._runner.run(levelAdmission.python_node(plan, identity.node_id), view, identity, registration,
                                      self._executors[registration.executor_cls], pass_number=pass_number, level=level,
                                      explicit_input=explicit_input, apply_error_policy=apply_error_policy, on_prepared=on_prepared)
