from collections.abc import Callable
from contextlib import nullcontext
from time import time
from app.application.engine.contracts.invocation.inputWait import InteractionPort
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator

from pydantic import BaseModel
from app.application.engine.runtime.invocations.calls import dispatch, join, returns, slots
from app.application.engine.runtime.invocations.calls.livePayloads import LivePayloads
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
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
from app.dataModel.engine.dag.invocations.policy import IDENTITY_REQUIRED_BY_DEFAULT, require_positive_int
from app.dataModel.engine.dag.records import OutputRecord


class InvocationCoordinator:
    def __init__(self, plan: ExecutionPlan, graph: InvocationGraph, limit: int, interaction: InteractionPort | None = None,
                 *, protected: ProtectedValues | None = None):
        self.plan = plan
        self.graph = graph
        self.limit = limit
        self.interaction = interaction
        self.protected = protected
        if protected is not None:
            protected.check_graph(graph, restoring=True)
        self._live = LivePayloads()
        for record in graph.records.values():
            registration = plan.registrations.get(record.node_id)
            if not registration or (registration.contract.contract_id, registration.contract.version) != (
                record.contract_id, record.version
            ):
                raise RestoreFailure("invocation contract changed")
            plan.require_standard(record.node_id)
            if record.status == Status.RUNNING:
                record.status = Status.READY

    @property
    def limit(self) -> int:
        return self._limit

    @limit.setter
    def limit(self, value: int) -> None:
        limit = require_positive_int(value)
        self.graph.require_capacity(limit)
        self._limit = limit

    @classmethod
    def create(cls, plan: ExecutionPlan, execution_id: ExecutionId, revision: PlanRevision,
               root: NodeId, limit: int, input: BaseModel | None, identity_required: bool = IDENTITY_REQUIRED_BY_DEFAULT,
               *, protected: ProtectedValues | None = None):
        instance = root_plan_instance()
        graph = InvocationGraph(execution_id=execution_id, revision=revision,
                                identity_required=identity_required,
                                root=invocation_id(instance, root), registry=CheckpointCodec.registry(plan), records={})
        coordinator = cls(plan, graph, limit)
        with (protected.stage_call() if protected is not None else nullcontext(None)) as evidence:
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
        if not outputs:
            return
        allowed = set(self.plan.prior_phase_dependencies(self.graph.records[self.graph.root].node_id))
        for output in outputs:
            record, terminal = dependencies.prior_binding(self, allowed, output)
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
        if self.protected is not None:
            self.protected.check_graph(self.graph)
        self.graph.revision = revision
        self.graph.pass_number += 1
        root_record = self.allocate(root, instance)
        self.graph.root = root_record.invocation_id
        pending = self.graph.invalidated(instance, reusable)
        if self.protected is not None:
            self.protected.next_pass(self.graph, pending)
        for record in self.graph.records.values():
            if record.invocation_id not in pending:
                continue
            if record.attempt_counter:
                record.step_index += 1
            record.step_attempts = 0
            record.status = Status.READY
            record.input = None
            record.continuation = None
            record.terminal = None
            for slot in Slot:
                self._live.discard(record, slot)
            record.state_contract = None
            record.error_index = None
            record.gate_task = record.gate_reason = None
            record.reads = ()
            record.domain_reads = ()

    def children(self, parent: InvocationRecord, step: int):
        return self.graph.call_children(parent, step)

    def begin(self, record: InvocationRecord) -> None:
        self.require_owned(record)
        if self.protected is not None:
            self.protected.check_graph(self.graph)
        elif record.continuation is not None:
            join.check_joins(self.graph)
        if record.status != Status.READY:
            raise ValueError("attempt requires READY invocation")
        with self._live.transition(record):
            self._live.discard(record, Slot.TERMINAL)
            record.status = Status.RUNNING
            record.attempt_counter += 1
            record.step_attempts += 1
            record.plan_revision = self.graph.revision

    def finish(self, record: InvocationRecord, identity: ExecutionIdentity, effect: StepEffect) -> None:
        self.require_owned(record)
        if isinstance(effect.step, (Commit, Rollback)):
            raise TypeError("provisional command cannot complete an invocation")
        if identity != record.identity():
            raise ValueError("stale RETURN attempt")
        if record.status != Status.RUNNING:
            returns.verify_replay(self, record, effect)
            return
        if effect.step is not None:
            self._apply_step(record, effect.step, effect)
            return
        self._record_effect(record, effect)
        if effect.error is not None:
            contract = self.plan.registrations[record.node_id].contract
            variant = returns.declared_error(self, record, effect.error)
            if variant is not None:
                index, error_type = variant
                if contract.retry_policy is not None and contract.retry_policy(effect.error, record.step_attempts):
                    self._live.discard(record, Slot.TERMINAL)
                    record.status = Status.READY
                    return
                if self.protected is not None:
                    candidate = record.model_copy()
                    candidate.error_index = index
                    wire = self.protected.encode(candidate, Slot.TERMINAL, effect.error, error_type)
                else:
                    wire = self.encode_slot(record, Slot.TERMINAL, effect.error, error_type)
                record.error_index = index
                record.terminal = wire
                self._remember(record, Slot.TERMINAL, effect.error)
        status = Status.CANCELLED if effect.cancelled else Status.FAILED
        if effect.error is None:
            self._empty_return(record, status)
        else:
            record.status = status
        if effect.gate is not None and record.invocation_id == self.graph.root:
            record.gate_task = effect.gate.next_task_type.value
            record.gate_reason = effect.gate.reason

    def _prepared(self, record: InvocationRecord, effect: StepEffect) -> BaseModel | None:
        return effect.prepared if record.input is None or self.protected is not None else None

    def _record_effect(self, record: InvocationRecord, effect: StepEffect,
                       call: dispatch.PreparedCall | None = None) -> None:
        if call is not None:
            if call.input_wire is not None:
                record.input = call.input_wire
            record.state_contract = call.binding
            record.continuation = call.state_wire
            record.status = Status.WAITING_CALLS
        elif (prepared := self._prepared(record, effect)) is not None:
            self.prepare(record, prepared)
        record.diagnostics += effect.diagnostics
        record.reads += effect.reads
        record.domain_reads += effect.domain_reads

    def _dispatch(self, parent: InvocationRecord, outcome: SuspendedCall[BaseModel] | CallGroup[BaseModel],
                  effect: StepEffect) -> None:
        protected = self.protected
        if protected is not None:
            protected.check_graph(self.graph)
        prepared = self._prepared(parent, effect)
        with (protected.stage_call() if protected is not None else nullcontext(None)) as evidence:
            draft = self.graph.model_copy()
            draft.records = self.graph.records.copy()
            candidate = parent.model_copy()
            draft.records[parent.invocation_id] = candidate
            allocation = dispatch.Allocation(self.plan, slots.InvocationSlots(draft, evidence), self.limit)
            call = dispatch.prepare(allocation, candidate, outcome, prepared)
            if call is None:
                return
            self._record_effect(candidate, effect, call)
            if evidence is not None:
                evidence.check_graph(draft)
            self._record_effect(parent, effect, call)
            draft.records[parent.invocation_id] = parent
            self.graph.records.update(draft.records)
        if prepared is not None:
            self._remember(parent, Slot.INPUT, prepared)
        self._remember(parent, Slot.CONTINUATION, outcome.state)
        for child, value in call.inputs:
            self._remember(child, Slot.INPUT, value)

    def accept(self, parent: InvocationRecord, outcome: NodeStep[BaseModel, BaseModel]) -> None:
        self._apply_step(parent, outcome, StepEffect(step=outcome))

    def _apply_step(self, parent: InvocationRecord, outcome: NodeStep[BaseModel, BaseModel],
                    effect: StepEffect) -> None:
        self.require_owned(parent)
        replay = parent.status == Status.WAITING_CALLS and isinstance(outcome, (SuspendedCall, CallGroup))
        if (parent.status != Status.RUNNING and not replay) or not parent.attempt_counter or not parent.step_attempts:
            raise ValueError("step requires a running attempt or a waiting CALL replay")
        if isinstance(outcome, (SuspendedCall, CallGroup)):
            self._dispatch(parent, outcome, effect)
            return
        if isinstance(outcome, (Commit, Rollback)):
            raise TypeError("provisional command cannot complete an invocation")
        self._record_effect(parent, effect)
        contract = self.plan.registrations[parent.node_id].contract
        if isinstance(outcome, Complete):
            parent.terminal = self.encode_slot(parent, Slot.TERMINAL, outcome.output, contract.output_type)
            self._remember(parent, Slot.TERMINAL, outcome.output)
            parent.status = Status.SUCCEEDED
            return
        if contract.continuation is None:
            raise TypeError("undeclared invocation outcome")
        if self.protected is not None:
            raise RestoreFailure("protected input wait requires external evidence")
        state = self.encode_slot(parent, Slot.CONTINUATION, outcome.state, contract.continuation.state_type)
        InputWaitCoordinator.open(self.graph, parent, outcome.wait_spec, contract.input_wait, self.interaction)
        parent.state_contract = (contract.continuation.contract_id, contract.continuation.version)
        parent.continuation = state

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
                        if not record.attempt_counter:
                            record.attempt_counter += 1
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
