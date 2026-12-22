from collections.abc import Callable, Generator
from contextlib import contextmanager, nullcontext
from time import time
from app.application.engine.contracts.invocation.inputWait import InteractionPort
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator

from pydantic import BaseModel
from app.application.engine.runtime.invocations.calls import dispatch, join, returns, slots
from app.application.engine.runtime.invocations import transition
from app.application.engine.runtime.invocations.calls.livePayloads import LivePayloads
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec, admit_records
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.dag.workflow import dependencies

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import CallGroup, Commit, Complete, NodeStep, Rollback, SuspendedCall
from app.application.engine.contracts.invocation.resumeEvent import CallResults
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.dataModel.engine.dag.identity import (
    ExecutionId, ExecutionIdentity, InvocationId, NodeId, PlanInstanceId, PlanRevision,
    invocation_id, root_plan_instance, validate_plan_instance,
)
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status
from app.dataModel.engine.dag.invocations.policy import IDENTITY_REQUIRED_BY_DEFAULT
from app.dataModel.engine.dag.records import OutputRecord


class InvocationCoordinator:
    def __init__(self, plan: ExecutionPlan, graph: InvocationGraph, limit: int, interaction: InteractionPort | None = None,
                 *, protected: ProtectedValues | None = None):
        self.plan = plan
        self.graph = graph
        self.limit = limit
        self.interaction = interaction
        self.protected = protected
        admit_records(plan, graph, protected)
        self._live = LivePayloads()
        for record in graph.records.values():
            if record.status == Status.RUNNING:
                record.status = Status.READY

    @property
    def limit(self) -> int:
        return self._limit

    @limit.setter
    def limit(self, value: int) -> None:
        self.graph.require_capacity(value)
        self._limit = value

    @classmethod
    def create(cls, plan: ExecutionPlan, execution_id: ExecutionId, revision: PlanRevision,
               root: NodeId, limit: int, input: BaseModel | None, identity_required: bool = IDENTITY_REQUIRED_BY_DEFAULT,
               *, protected: ProtectedValues | None = None):
        instance = root_plan_instance()
        graph = InvocationGraph(execution_id=execution_id, revision=revision,
                                identity_required=identity_required,
                                root=invocation_id(instance, root), registry=CheckpointCodec.registry(plan), records={})
        coordinator = cls(plan, graph, limit)
        with (protected.stage() if protected is not None else nullcontext(None)) as evidence:
            if evidence is not None:
                evidence.start(graph)
                coordinator.protected = evidence
            record = coordinator.allocate(root, instance)
            if input is not None:
                coordinator.prepare(record, input)
        coordinator.protected = protected
        return coordinator

    @property
    def _slots(self) -> slots.InvocationSlots:
        return slots.InvocationSlots(self.graph, self.protected)

    def require_owned(self, record: InvocationRecord) -> None:
        self._slots.require_owned(record)

    def prepare(self, record: InvocationRecord, value: BaseModel) -> None:
        self.require_owned(record)
        expected = self.plan.registrations[record.node_id].contract.input_type
        record.input = self.encode_slot(record, Slot.INPUT, value, expected)
        self._remember(record, Slot.INPUT, value)

    def encode_slot(self, record: InvocationRecord, slot: Slot, value: BaseModel, expected: type[BaseModel],
                    *, caller: InvocationRecord | None = None) -> str:
        return self._slots.write(record, slot, value, expected, caller=caller)

    def _remember(self, record: InvocationRecord, slot: Slot, value: BaseModel) -> None:
        if self.graph.identity_required:
            self._live.remember(record, slot, value)

    def clear_live(self) -> None:
        self._live.clear()

    def payload[T: BaseModel](self, record: InvocationRecord, slot: Slot, expected: type[T]) -> T:
        return self._slots.read(record, slot, expected, self._live)

    encode = staticmethod(slots.encode)

    def allocate(self, node_id: NodeId, instance: PlanInstanceId) -> InvocationRecord:
        return dispatch.Allocation(self.plan, self._slots, self.limit).allocate(node_id, instance)

    def bind_published(self, outputs: tuple[OutputRecord[BaseModel], ...]) -> None:
        with self.stage_bindings(outputs):
            pass

    @contextmanager
    def stage_bindings(self, outputs: tuple[OutputRecord[BaseModel], ...]) -> Generator[None]:
        """Admit the entire batch first and publish only after successful restore checks."""
        bindings = dependencies.prepare_bindings(self, outputs)
        yield
        for record, terminal, output in bindings:
            if record.status == Status.READY:
                record.terminal = terminal
                record.plan_revision = output.identity.plan_revision
                record.attempt_counter = output.identity.attempt
                record.reads = output.reads
                record.domain_reads = output.domain_reads
                record.status = Status.SUCCEEDED
            self._remember(record, Slot.TERMINAL, output.output)

    def next_pass(self, root: NodeId, revision: PlanRevision, reusable: set[InvocationId],
                  instance: PlanInstanceId) -> None:
        instance = validate_plan_instance(instance)
        with transition.stage(self.graph, self.protected) as staged:
            draft = staged.graph
            draft.revision = revision
            draft.pass_number += 1
            draft.root = dispatch.Allocation(self.plan, staged, self.limit).allocate(root, instance).invocation_id
            pending = draft.invalidated(instance, reusable)
            if staged.protected is not None:
                staged.protected.next_pass(draft, pending)
            self.graph.records.update(draft.records)
            self.graph.revision, self.graph.pass_number, self.graph.root = revision, draft.pass_number, draft.root
        transition.reset(self.graph, pending, self._live)

    def reset_attempts(self, pending: set[InvocationId]) -> None:
        if not pending:
            return
        graph = self.graph
        if self.protected is not None:
            self.protected.check_graph(graph)
            self.protected.next_pass(graph, pending)
        transition.reset(graph, pending, self._live)

    def refresh_preparation(self, record: InvocationRecord, view: PublishedDAGReadView) -> None:
        """A checked, unchanged input keeps the completed interaction at its original step."""
        self.require_owned(record)
        if (self.protected is not None or self.graph.identity_required or record.status != Status.SUCCEEDED
                or view.execution_id != record.execution_id or view.consumer != record.node_id
                or not record.accepts_reads(view.dependency_reads)):
            raise RestoreFailure("incompatible preparation for accepted input")
        self._open_attempt(record)
        record.reads, record.domain_reads = view.dependency_reads, view.domain_reads

    def children(self, parent: InvocationRecord, step: int):
        return self.graph.call_children(parent, step)

    def begin(self, record: InvocationRecord) -> None:
        self.require_owned(record)
        if self.protected is not None:
            self.protected.check_graph(self.graph)
        else:
            join.check_joins(self.graph)
        if record.status != Status.READY:
            raise ValueError("attempt requires READY invocation")
        with self._live.transition(record):
            self._open_attempt(record)
            record.status = Status.RUNNING
            record.step_attempts += 1

    def _open_attempt(self, record: InvocationRecord) -> None:
        self._live.discard(record, Slot.TERMINAL)
        record.attempt_counter += 1
        record.plan_revision = self.graph.revision

    def _require_ordinary(self, record: InvocationRecord, step: NodeStep[BaseModel, BaseModel] | None) -> None:
        self.require_owned(record)
        if isinstance(step, (Commit, Rollback)):
            raise TypeError("provisional command cannot complete an invocation")

    def finish(self, record: InvocationRecord, identity: ExecutionIdentity, effect: StepEffect) -> None:
        self._require_ordinary(record, effect.step)
        if identity != record.identity():
            raise ValueError("stale RETURN attempt")
        if record.status != Status.RUNNING:
            returns.verify_replay(self, record, effect)
            return
        if effect.step is not None:
            self._apply_step(record, effect.step, effect)
            return
        self._return(record, effect)

    def _return(self, record: InvocationRecord, effect: StepEffect) -> None:
        prepared = self._prepared(record, effect)
        with transition.stage(self.graph, self.protected) as staged:
            result = returns.prepare(self, staged, record, effect)
            candidate = record.model_copy()
            if prepared is not None:
                expected = self.plan.registrations[record.node_id].contract.input_type
                candidate.input = staged.write(record, Slot.INPUT, prepared, expected)
            transition.append_history(candidate, effect)
            candidate.error_index, candidate.terminal = result.error_index, result.wire
            candidate.status = result.status
            if effect.gate is not None and result.status == Status.FAILED and self.in_root_plan(record):
                candidate.gate_task = effect.gate.next_task_type.value
                candidate.gate_reason = effect.gate.reason
            transition.publish_return(staged, record, candidate)
        if prepared is not None:
            self._remember(record, Slot.INPUT, prepared)
        if result.value is not None:
            self._remember(record, Slot.TERMINAL, result.value)
        else:
            self._live.discard(record, Slot.TERMINAL)

    def in_root_plan(self, record: InvocationRecord) -> bool:
        return record.plan_instance_id == self.graph.records[self.graph.root].plan_instance_id

    def _prepared(self, record: InvocationRecord, effect: StepEffect) -> BaseModel | None:
        return effect.prepared if record.input is None or self.protected is not None else None

    def _dispatch(self, parent: InvocationRecord, outcome: SuspendedCall[BaseModel] | CallGroup[BaseModel],
                  effect: StepEffect) -> None:
        with transition.stage(self.graph, self.protected) as staged:
            prepared = self._prepared(parent, effect)
            draft = staged.graph
            candidate = parent.model_copy()
            draft.records[parent.invocation_id] = candidate
            allocation = dispatch.Allocation(self.plan, staged, self.limit)
            call = dispatch.prepare(allocation, candidate, outcome, prepared)
            if call is None:
                return
            transition.apply_call(candidate, effect, call)
            if staged.protected is not None:
                staged.protected.check_graph(draft)
            else:
                join.check_joins(draft)
            transition.apply_call(parent, effect, call)
            draft.records[parent.invocation_id] = parent
            self.graph.records.update(draft.records)
        if prepared is not None:
            self._remember(parent, Slot.INPUT, prepared)
        self._remember(parent, Slot.CONTINUATION, call.state)
        for child, value in call.inputs:
            self._remember(child, Slot.INPUT, value)

    def accept(self, parent: InvocationRecord, outcome: NodeStep[BaseModel, BaseModel]) -> None:
        self._require_ordinary(parent, outcome)
        self._apply_step(parent, outcome, StepEffect(step=outcome))

    def _apply_step(self, parent: InvocationRecord, outcome: NodeStep[BaseModel, BaseModel],
                    effect: StepEffect) -> None:
        replay = parent.status == Status.WAITING_CALLS and isinstance(outcome, (SuspendedCall, CallGroup))
        if (parent.status != Status.RUNNING and not replay) or not parent.attempt_counter or not parent.step_attempts:
            raise ValueError("step requires a running attempt or a waiting CALL replay")
        if isinstance(outcome, (SuspendedCall, CallGroup)):
            self._dispatch(parent, outcome, effect)
            return
        if isinstance(outcome, Complete):
            self._return(parent, effect)
            return
        contract = self.plan.registrations[parent.node_id].contract
        if contract.continuation is None:
            raise TypeError("undeclared invocation outcome")
        if self.protected is not None:
            raise RestoreFailure("protected input wait requires external evidence")
        prepared = self._prepared(parent, effect)
        candidate = parent.model_copy()
        if prepared is not None:
            candidate.input = self.encode_slot(parent, Slot.INPUT, prepared, contract.input_type)
        transition.append_history(candidate, effect)
        state = self.encode_slot(parent, Slot.CONTINUATION, outcome.state, contract.continuation.state_type)
        candidate.state_contract = (contract.continuation.contract_id, contract.continuation.version)
        candidate.continuation = state
        InputWaitCoordinator.open(self.graph, parent, outcome.wait_spec, contract.input_wait, self.interaction)
        parent.accepted_call = None
        parent.input, parent.state_contract, parent.continuation = candidate.input, candidate.state_contract, candidate.continuation
        parent.diagnostics, parent.reads, parent.domain_reads = candidate.diagnostics, candidate.reads, candidate.domain_reads
        if prepared is not None:
            self._remember(parent, Slot.INPUT, prepared)

    def _empty_return(self, record: InvocationRecord, status: Status) -> None:
        if self.protected is not None:
            self.protected.record_empty_return(record, status)
        record.status = status

    def ready(self, *, clock: Callable[[], float] = time) -> tuple[InvocationRecord, ...]:
        if self.protected is not None:
            self.protected.check_graph(self.graph)
        else:
            join.check_joins(self.graph)
        changed = True
        while changed:
            changed = False
            for action in join.pending(self.graph):
                changed = True
                if isinstance(action, join.FailedPrerequisite):
                    record = action.consumer
                    with self._live.transition(record):
                        self._open_attempt(record)
                        record.diagnostics += (returns.prerequisite_diagnostic(
                            self.plan, action, self.graph.pass_number, clock()),)
                        self._empty_return(record, Status.FAILED)
                else:
                    with self._live.transition(action):
                        action.step_index += 1
                        action.step_attempts = 0
                        action.status = Status.READY
        return join.runnable(self.graph)

    def view(self, record: InvocationRecord) -> PublishedDAGReadView:
        return dependencies.view(self, record)

    def event(self, parent: InvocationRecord) -> CallResults:
        return returns.event(self, parent)
