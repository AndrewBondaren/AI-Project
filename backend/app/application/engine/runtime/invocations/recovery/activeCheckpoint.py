from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import BaseModel

from app.application.engine.contracts.executionBindings import ExecutionResult, LifecycleBinding
from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import Checkpoint, Claim, RestoreFailure
from app.application.engine.contracts.invocation.inputWait import Failed
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.lifecycle.executionSnapshotService import ExecutionSnapshotService
from app.application.engine.runtime.dag.lifecycle.passExecution import PassExecution
from app.application.engine.runtime.execution.llm.llmRequest import LLMExecutionOptions
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.recovery.restoredOutputs import validate_outputs
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator
from app.application.engine.runtime.invocations.ownedExecution import OwnedExecution
from app.application.engine.runtime.invocations.protectedResponse import response_codec
from app.application.engine.runtime.invocations.sessionFrame import SessionFrame
from app.dataModel.engine.dag.diagnostics import CancellationRequest
from app.dataModel.engine.dag.identity import DomainRevision
from app.dataModel.engine.dag.invocations.record import CompletedOutcome, FailedOutcome, InvocationGraph


@dataclass(frozen=True)
class AdmittedCheckpoint:
    source: Checkpoint
    graph: InvocationGraph
    plan: ExecutionPlan


class ActiveCheckpoint[O: BaseModel, S: BaseModel]:
    def __init__(
        self, binding: LifecycleBinding[O], snapshots: ExecutionSnapshotService[S], registry: NodeRegistry,
        passes: PassExecution[O, S], *, enable_stop_intent: bool,
    ) -> None:
        self._binding = binding
        self._snapshots = snapshots
        self._registry = registry
        self._passes = passes
        self._enable_stop_intent = enable_stop_intent

    def admit(self, saved: Checkpoint, header: InvocationGraph, frame: SessionFrame,
              settings: InvocationOptions) -> AdmittedCheckpoint:
        assert frame.cursor is not None and header.session is not None
        try:
            header.require_active_capacity(settings.invocation_limit)
            revision, plan = self._binding.compile(frame.cursor.task_type, frame.metadata.pass_number)
            graph = CheckpointCodec.decode(saved.blob, plan)
            if graph.initial_task is None and frame.metadata.pass_number == 0:
                graph.initial_task = frame.cursor.task_type.value
            if revision != graph.revision or plan.invocation_root != graph.records[graph.root].node_id:
                raise ValueError("durable plan changed")
            return AdmittedCheckpoint(saved, graph, plan)
        except RestoreFailure:
            raise
        except (ValueError, KeyError, TypeError) as exc:
            raise RestoreFailure("incompatible durable execution") from exc

    async def resume(
        self, admitted: AdmittedCheckpoint, claim: Claim,
        settings: InvocationOptions, max_passes: int, options: LLMExecutionOptions,
        confirmed: Mapping[str, DomainRevision] | None, cancellation: CancellationRequest | None,
    ) -> ExecutionResult[O]:
        graph, plan = admitted.graph, admitted.plan
        assert graph.session is not None
        owned = OwnedExecution(settings.store, claim, admitted.source.revision, graph, settings.lease_seconds)
        try:
            await validate_outputs(graph, plan)
            if graph.cancellation is not None or graph.failure is not None:
                diagnostic = graph.cancellation or graph.failure or "execution failed"
                if self._enable_stop_intent:
                    await owned.stop(FailedOutcome(diagnostic=diagnostic))
                return Failed(diagnostic)
            if graph.waiting_for_input:
                return InputWaitCoordinator.waiting(graph, plan)
            if graph.response is not None:
                result = response_codec(self._binding.response_type).validate_json(graph.response)
                if self._enable_stop_intent:
                    await owned.stop(CompletedOutcome(result_json=graph.response))
                return result
            state = await self._snapshots.decode(graph.session, self._registry)
        except RestoreFailure:
            raise
        except (ValueError, KeyError, TypeError) as exc:
            raise RestoreFailure("incompatible durable execution") from exc
        return await self._passes.run(state, plan, max_passes, options, confirmed, cancellation, owned)
