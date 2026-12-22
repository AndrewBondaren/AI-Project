import asyncio
from collections.abc import Mapping
from app.ids import runtime_uid

from pydantic import BaseModel

from app.application.cancellation.typed.snapshotStore import SnapshotStore
from app.application.engine.contracts.executionBindings import ExecutionCursor, ExecutionResult, LifecycleBinding, PassStage
from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.dag.lifecycle.admissionValidation import validate_resume, validate_run
from app.application.engine.runtime.dag.lifecycle.executionSnapshotService import ExecutionSnapshotService
from app.application.engine.runtime.dag.lifecycle.passExecution import PassExecution
from app.application.engine.runtime.dag.lifecycle.sessionRecovery import SessionRecovery
from app.application.engine.runtime.execution.llm.llmRequest import LLMExecutionOptions
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.ownedExecution import OwnedExecution
from app.application.engine.contracts.invocation.executionStore import CheckpointChanged, RestoreFailure
from app.application.engine.runtime.invocations.recovery.executionRecovery import ExecutionRecovery
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.diagnostics import CancellationRequest
from app.dataModel.engine.dag.identity import DomainRevision, ExecutionId
from app.dataModel.engine.dag.invocations.record import ExecutionResponseStatus


class ExecutionAdmission[O: BaseModel, S: BaseModel]:
    def __init__(
        self, settings: InvocationOptions | None, registry: NodeRegistry, binding: LifecycleBinding[O],
        snapshots: ExecutionSnapshotService[S], store: SnapshotStore[S], sessions: SessionRecovery[O, S],
        recovery: ExecutionRecovery[O, S], passes: PassExecution[O, S],
    ) -> None:
        self._settings = settings
        self._registry = registry
        self._binding = binding
        self._snapshots = snapshots
        self._store = store
        self._sessions = sessions
        self._recovery = recovery
        self._passes = passes
        self._active: set[ExecutionId] = set()

    def _enter(self, execution_id: ExecutionId) -> None:
        if execution_id in self._active:
            raise RuntimeError("execution is already running")
        self._active.add(execution_id)

    async def run(
        self, execution_id: ExecutionId, task_type: TaskType, *, max_passes: int, options: LLMExecutionOptions,
        confirmed_domain_revisions: Mapping[str, DomainRevision] | None = None, cancellation: CancellationRequest | None = None,
    ) -> ExecutionResult[O]:
        validate_run(execution_id, max_passes, task_type, options)
        self._enter(execution_id)
        try:
            if self._store.load(execution_id) is not None:
                raise ValueError("saved execution requires resume")
            settings = self._settings
            if settings is not None:
                try:
                    existing = await settings.store.load(execution_id)
                except KeyError:
                    pass
                else:
                    if existing.stop_intent is not None or (settings.identity_required and
                            (existing.final_revision is not None or existing.status == ExecutionResponseStatus.COMPLETED)):
                        return await self._recovery.resume(execution_id, settings, max_passes, options,
                                                           confirmed_domain_revisions, cancellation, task_type)
                    if settings.identity_required:
                        raise RestoreFailure("identity-required invocation cannot reopen an existing checkpoint")
            revision, plan = self._binding.compile(task_type, 0)
            state = ExecutionState(execution_id, self._registry, plan_revision=revision)
            fresh: InvocationCoordinator | None = None
            try:
                state.set_cursor(ExecutionCursor(task_type, PassStage.PRE_LLM))
                if settings is not None and plan.invocation_root is not None:
                    fresh = InvocationCoordinator.create(
                        plan, execution_id, revision, plan.invocation_root, settings.invocation_limit, None,
                        settings.identity_required,
                    )
                    graph = fresh.graph
                    if settings.interaction is not None:
                        graph.interaction_owner = settings.interaction.owner
                    elif any(contract.input_wait for contract in graph.registry):
                        raise ValueError("WAIT_INPUT requires an application interaction binding")
                    graph.initial_task = task_type.value
                    graph.session = self._snapshots.encode(state, self._registry)
                    await settings.store.create(execution_id, CheckpointCodec.encode(graph))
            except BaseException:
                state.release()
                raise
            if settings is not None and plan.invocation_root is not None:
                if settings.identity_required:
                    try:
                        if fresh is None:
                            raise RestoreFailure("missing fresh invocation")
                        expected_blob = CheckpointCodec.encode(fresh.graph)
                        while True:
                            before = await settings.store.load(execution_id)
                            if (before.revision != 0 or before.stop_intent is not None
                                    or before.blob != expected_blob or before.status != fresh.graph.checkpoint_status()):
                                raise RestoreFailure("fresh identity checkpoint changed before claim")
                            before.checked_graph()
                            try:
                                claim = await settings.store.claim(execution_id, runtime_uid(), settings.lease_seconds,
                                                                   expected=before)
                                break
                            except CheckpointChanged:
                                continue
                    except BaseException:
                        state.release()
                        raise
                    worker_started = False
                    try:
                        saved = await settings.store.load_claimed(claim)
                        if saved != before or claim.execution_id != execution_id:
                            raise RestoreFailure("fresh identity checkpoint changed before claim")
                        owned = OwnedExecution(settings.store, claim, saved.revision, fresh.graph,
                                               settings.lease_seconds, fresh)
                        worker = asyncio.create_task(self._passes.run(state, plan, max_passes, options,
                                                                       confirmed_domain_revisions, cancellation, owned))
                        worker_started = True
                        try:
                            while not worker.done():
                                done, _ = await asyncio.wait((worker,), timeout=settings.lease_seconds / 3)
                                if not done:
                                    await settings.store.renew(claim, settings.lease_seconds)
                            return worker.result()
                        finally:
                            if not worker.done():
                                worker.cancel()
                            while not worker.done():
                                try:
                                    await asyncio.shield(worker)
                                except asyncio.CancelledError:
                                    pass
                                except Exception:
                                    break
                    finally:
                        if not worker_started:
                            state.release()
                        fresh.clear_live()
                        await settings.store.release(claim)
                state.release()
                return await self._recovery.resume(execution_id, settings, max_passes, options,
                                                   confirmed_domain_revisions, cancellation, task_type)
            return await self._passes.run(state, plan, max_passes, options, confirmed_domain_revisions, cancellation)
        finally:
            self._active.discard(execution_id)

    async def resume(
        self, execution_id: ExecutionId, *, max_passes: int, options: LLMExecutionOptions,
        confirmed_domain_revisions: Mapping[str, DomainRevision] | None = None, cancellation: CancellationRequest | None = None,
    ) -> ExecutionResult[O]:
        validate_resume(execution_id, max_passes, options)
        self._enter(execution_id)
        try:
            invocation_options = self._settings
            if invocation_options is not None:
                try:
                    await invocation_options.store.load(execution_id)
                except KeyError:
                    pass
                else:
                    return await self._recovery.resume(execution_id, invocation_options, max_passes, options,
                                                       confirmed_domain_revisions, cancellation)
            state, plan = await self._sessions.restore(execution_id, max_passes)
            return await self._passes.run(state, plan, max_passes, options, confirmed_domain_revisions, cancellation)
        finally:
            self._active.discard(execution_id)
