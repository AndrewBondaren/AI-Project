from copy import copy
from time import time
from app.application.engine.contracts.invocation.inputWait import InteractionPort, WaitInput
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator

from pydantic import BaseModel
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from app.dataModel.engine.dag.diagnostics import ExecutionDiagnostic, ExecutionEventCode, ExecutionSeverity
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues, error_variant, round_trip
from app.application.engine.runtime.invocations.valueProjection import project
from app.dataModel.validation.immutableValue import validate_immutable

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import CallGroup, Commit, Complete, NodeStep, Rollback, SuspendedCall
from app.application.engine.contracts.invocation.resumeEvent import (
    CallCancelled, CallFailure, CallResults, CallRuntimeFailure, CallSuccess, ReturnedCall,
)
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.dataModel.engine.dag.identity import ExecutionId, ExecutionIdentity, InvocationId, NodeId, PlanInstanceId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status
from app.dataModel.engine.dag.records import OutputRecord


class InvocationCoordinator:
    def __init__(self, plan: ExecutionPlan, graph: InvocationGraph, limit: int, interaction: InteractionPort | None = None,
                 *, protected: ProtectedValues | None = None):
        if limit < 1:
            raise ValueError("invocation limit must be positive")
        self.plan = plan
        self.graph = graph
        self.limit = limit
        self.interaction = interaction
        self.protected = protected
        if protected is not None:
            protected.check_graph(graph, restoring=True)
        # These admitted objects belong to this owner generation, never to a checkpoint.
        self._live: dict[tuple[InvocationId, Slot], tuple[str, BaseModel, int, PlanRevision, int]] = {}
        for record in graph.records.values():
            registration = plan.registrations.get(record.node_id)
            if not registration or (registration.contract.contract_id, registration.contract.version) != (
                record.contract_id, record.version
            ):
                raise RestoreFailure("invocation contract changed")
            plan.require_standard(record.node_id)
            if record.status == Status.RUNNING:
                record.status = Status.READY

    @classmethod
    def create(cls, plan: ExecutionPlan, execution_id: ExecutionId, revision: PlanRevision,
               root: NodeId, limit: int, input: BaseModel | None, identity_required: bool = False,
               *, protected: ProtectedValues | None = None):
        graph = InvocationGraph(execution_id=execution_id, revision=revision,
                                identity_required=identity_required,
                                root=InvocationId(f"root/{root}"), registry=CheckpointCodec.registry(plan), records={})
        if protected is not None:
            protected.start(graph)
        coordinator = cls(plan, graph, limit, protected=protected)
        record = coordinator.allocate(root, PlanInstanceId("root"))
        if input is not None:
            coordinator.prepare(record, input)
        return coordinator

    def prepare(self, record: InvocationRecord, value: BaseModel) -> None:
        expected = self.plan.registrations[record.node_id].contract.input_type
        record.input = self._encode(record, Slot.INPUT, value, expected)
        self._remember(record, Slot.INPUT, value)

    def _encode(self, record: InvocationRecord, slot: Slot, value: BaseModel, expected: type[BaseModel],
                *, caller: InvocationRecord | None = None) -> str:
        if self.protected is not None:
            return self.protected.encode(record, slot, value, expected, caller=caller)
        return self.encode(value, expected)

    def _remember(self, record: InvocationRecord, slot: Slot, value: BaseModel) -> None:
        if self.graph.identity_required:
            self._live[(record.invocation_id, slot)] = (
                slot.require(record), value, record.attempt_counter, record.plan_revision, record.step_index,
            )

    def _refresh(self, record: InvocationRecord, *slots: Slot, previous: tuple[int, PlanRevision, int]) -> None:
        for slot in slots:
            saved = self._live.get((record.invocation_id, slot))
            if saved is not None:
                if saved[2:] != previous or saved[0] != slot.field.select(record):
                    raise RestoreFailure("stale live payload cannot cross invocation transition")
                self._remember(record, slot, saved[1])

    def clear_live(self) -> None:
        self._live.clear()

    def payload[T: BaseModel](self, record: InvocationRecord, slot: Slot, expected: type[T]) -> T:
        if self.protected is not None:
            self.protected.check_identity(self.graph)
        wire = slot.require(record)
        if self.graph.identity_required:
            saved = self._live.get((record.invocation_id, slot))
            if (saved is None or saved[0] != wire or not isinstance(saved[1], expected) or
                    saved[2:] != (record.attempt_counter, record.plan_revision, record.step_index)):
                raise RestoreFailure("identity-required invocation lost its live payload")
            if self.protected is not None:
                return self.protected.decode(record, slot, wire, expected, live=saved[1])
            return saved[1]
        if self.protected is not None:
            return self.protected.decode(record, slot, wire, expected)
        return expected.model_validate_json(wire)

    @staticmethod
    def encode(value: BaseModel, expected: type[BaseModel]) -> str:
        if not isinstance(value, expected):
            raise TypeError("invocation payload differs from registered type")
        validate_immutable(value)
        wire, _ = round_trip(value, expected)
        return wire

    def allocate(self, node_id: NodeId, instance: PlanInstanceId) -> InvocationRecord:
        self.plan.require_standard(node_id)
        key = InvocationId(f"{instance}/{node_id}")
        if key in self.graph.records:
            return self.graph.records[key]
        node = self.plan.nodes[node_id].node
        deps = tuple(self.allocate(dep, instance).invocation_id for dep in node.deps)
        if len(self.graph.records) >= self.limit:
            raise ValueError("invocation limit exceeded")
        contract = self.plan.registrations[node_id].contract
        record = InvocationRecord(execution_id=self.graph.execution_id, invocation_id=key, node_id=node_id,
                                  plan_instance_id=instance, plan_revision=self.graph.revision, contract_id=contract.contract_id, version=contract.version,
                                  dependency_bindings=deps)
        self.graph.records[key] = record
        if self.protected is not None:
            self.protected.register(record, self.graph)
        return record

    def bind_published(self, outputs: tuple[OutputRecord[BaseModel], ...]) -> None:
        root = self.graph.records[self.graph.root]
        if not outputs:
            return
        allowed = set(self.plan.prior_phase_dependencies(root.node_id))
        for output in outputs:
            identity = output.identity
            record = self.graph.records.get(identity.invocation_id)
            if (record is None or record.node_id not in allowed or identity.execution_id != self.graph.execution_id
                    or record.plan_instance_id != root.plan_instance_id or record.node_id != identity.node_id):
                raise RestoreFailure("output is not from a prior-phase dependency of this root")
            contract = self.plan.registrations[record.node_id].contract
            if (output.contract_id, output.contract_version) != (contract.contract_id, contract.version):
                raise RestoreFailure("prior-phase output contract mismatch")
            if not record.accepts_reads(output.reads):
                raise RestoreFailure("foreign dependency read in prior-phase output")
            if self.protected is not None and record.status != Status.SUCCEEDED:
                raise RestoreFailure("prior-phase output lacks protected producer evidence")
            terminal = self._encode(record, Slot.TERMINAL, output.output, contract.output_type)
            if record.status == Status.SUCCEEDED:
                if (record.identity() != identity or record.terminal != terminal or
                        record.reads != output.reads or record.domain_reads != output.domain_reads):
                    raise RestoreFailure("conflicting prior-phase output")
                self._remember(record, Slot.TERMINAL, output.output)
                continue
            if record.status != Status.READY:
                raise RestoreFailure("prior-phase invocation cannot accept a published result")
            record.terminal = terminal
            record.plan_revision = identity.plan_revision
            record.attempt_counter = identity.attempt
            record.reads = output.reads
            record.domain_reads = output.domain_reads
            record.status = Status.SUCCEEDED
            self._remember(record, Slot.TERMINAL, output.output)

    def next_pass(self, root: NodeId, revision: PlanRevision, reusable: set[InvocationId],
                  instance: PlanInstanceId) -> None:
        if self.protected is not None:
            self.protected.check_graph(self.graph)
        self.graph.revision = revision
        self.graph.pass_number += 1
        root_record = self.allocate(root, instance)
        self.graph.root = root_record.invocation_id
        pending = {r.invocation_id for r in self.graph.records.values()
                   if r.plan_instance_id == instance and r.invocation_id not in reusable}
        while True:
            affected = {r.invocation_id for r in self.graph.records.values() if r.plan_instance_id == instance and
                        any(read.result and read.result.invocation_id in pending for read in r.reads)}
            if affected.issubset(pending):
                break
            pending.update(affected)
        if self.protected is not None:
            self.protected.next_pass(self.graph, pending)
        for record in self.graph.records.values():
            if record.plan_instance_id != instance or record.invocation_id not in pending:
                continue
            if record.attempt_counter:
                record.step_index += 1
            record.step_attempts = 0
            record.status = Status.READY
            record.input = None
            record.continuation = None
            record.terminal = None
            for slot in Slot:
                self._live.pop((record.invocation_id, slot), None)
            record.state_contract = None
            record.error_index = None
            record.gate_task = record.gate_reason = None
            record.reads = ()
            record.domain_reads = ()

    def children(self, parent: InvocationRecord, step: int):
        return tuple(r for r in self.graph.records.values()
                     if r.caller_invocation_id == parent.invocation_id and r.caller_step == step)

    def begin(self, record: InvocationRecord) -> None:
        if self.protected is not None:
            self.protected.check_graph(self.graph)
        if record.status != Status.READY:
            raise ValueError("attempt requires READY invocation")
        previous = (record.attempt_counter, record.plan_revision, record.step_index)
        self._live.pop((record.invocation_id, Slot.TERMINAL), None)
        record.status = Status.RUNNING
        record.attempt_counter += 1
        record.step_attempts += 1
        record.plan_revision = self.graph.revision
        self._refresh(record, Slot.INPUT, Slot.CONTINUATION, previous=previous)

    def finish(self, record: InvocationRecord, identity: ExecutionIdentity, effect: StepEffect) -> None:
        if isinstance(effect.step, (Commit, Rollback)):
            raise TypeError("provisional command cannot complete an invocation")
        if identity != record.identity():
            raise ValueError("stale RETURN attempt")
        if record.status != Status.RUNNING:
            if isinstance(effect.step, Complete) and record.status == Status.SUCCEEDED:
                expected = self.plan.registrations[record.node_id].contract.output_type
                if record.terminal == self._encode(record, Slot.TERMINAL, effect.step.output, expected):
                    return
            if effect.cancelled and record.status == Status.CANCELLED:
                return
            if effect.error is not None and record.status == Status.FAILED and record.error_index is not None:
                expected_error = error_variant(self.plan.registrations[record.node_id].contract.error_types, record.error_index)
                if (isinstance(effect.error, expected_error) and
                        record.terminal == self._encode(record, Slot.TERMINAL, effect.error, expected_error)):
                    return
            raise ValueError("conflicting or stale RETURN")
        if effect.step is not None:
            self._apply_step(record, effect.step, effect)
            return
        self._record_effect(record, effect)
        if effect.error is not None:
            contract = self.plan.registrations[record.node_id].contract
            for index, error_type in enumerate(contract.error_types):
                if self.protected is not None:
                    if type(effect.error) is not error_type:
                        continue
                    if contract.retry_policy is not None:
                        project(effect.error, error_type)
                elif not isinstance(effect.error, error_type):
                    continue
                if contract.retry_policy is not None and contract.retry_policy(effect.error, record.step_attempts):
                    self._live.pop((record.invocation_id, Slot.TERMINAL), None)
                    record.status = Status.READY
                    return
                candidate = record
                if self.protected is not None:
                    candidate = record.model_copy()
                    candidate.error_index = index
                wire = self._encode(candidate, Slot.TERMINAL, effect.error, error_type)
                record.error_index = index
                record.terminal = wire
                self._remember(record, Slot.TERMINAL, effect.error)
                break
            else:
                if self.protected is not None:
                    raise ValueError("undeclared protected error variant")
        record.status = Status.CANCELLED if effect.cancelled else Status.FAILED
        if effect.gate is not None and record.invocation_id == self.graph.root:
            record.gate_task = effect.gate.next_task_type.value
            record.gate_reason = effect.gate.reason

    def _record_effect(self, record: InvocationRecord, effect: StepEffect) -> None:
        if effect.prepared is not None and (record.input is None or self.protected is not None):
            self.prepare(record, effect.prepared)
        record.diagnostics += effect.diagnostics
        record.reads += effect.reads
        record.domain_reads += effect.domain_reads

    def accept(self, parent: InvocationRecord, outcome: NodeStep[BaseModel, BaseModel]) -> None:
        self._apply_step(parent, outcome, None)

    def _apply_step(self, parent: InvocationRecord, outcome: NodeStep[BaseModel, BaseModel],
                    effect: StepEffect | None) -> None:
        if self.protected is None or not isinstance(outcome, (SuspendedCall, CallGroup)):
            if effect is not None:
                self._record_effect(parent, effect)
            self._accept(parent, outcome)
            return
        self.protected.check_graph(self.graph)
        if self.graph.records.get(parent.invocation_id) is not parent:
            raise RestoreFailure("foreign protected CALL parent")
        # Keep the original graph visible to codecs until the entire group is admitted.
        with self.protected.stage_call() as evidence:
            draft = copy(self)
            draft.protected = evidence
            draft._live = self._live.copy()
            draft.graph = self.graph.model_copy()
            draft.graph.records = self.graph.records.copy()
            candidate = parent.model_copy()
            draft.graph.records[parent.invocation_id] = candidate
            if effect is not None:
                draft._record_effect(candidate, effect)
            draft._accept(candidate, outcome)
            evidence.check_graph(draft.graph)
            parent.input = candidate.input
            parent.state_contract = candidate.state_contract
            parent.continuation = candidate.continuation
            parent.diagnostics = candidate.diagnostics
            parent.reads = candidate.reads
            parent.domain_reads = candidate.domain_reads
            parent.status = candidate.status
            draft.graph.records[parent.invocation_id] = parent
            self.graph.records.update(draft.graph.records)
            self._live = draft._live

    def _accept(self, parent: InvocationRecord, outcome: NodeStep[BaseModel, BaseModel]) -> None:
        if isinstance(outcome, (Commit, Rollback)):
            raise TypeError("provisional command cannot complete an invocation")
        contract = self.plan.registrations[parent.node_id].contract
        if isinstance(outcome, Complete):
            parent.terminal = self._encode(parent, Slot.TERMINAL, outcome.output, contract.output_type)
            self._remember(parent, Slot.TERMINAL, outcome.output)
            parent.status = Status.SUCCEEDED
            return
        if contract.continuation is None:
            raise TypeError("undeclared invocation outcome")
        if self.protected is not None:
            if isinstance(outcome, WaitInput):
                raise RestoreFailure("protected input wait requires external evidence")
            requests = outcome.requests if isinstance(outcome, CallGroup) else (outcome,)
            if any(request.target not in contract.calls for request in requests):
                raise TypeError("undeclared CALL target")
            self.protected.admit_call(outcome.state, contract.continuation.state_type, requests)
        state_contract = (contract.continuation.contract_id, contract.continuation.version)
        if self.protected is not None:
            parent.state_contract = state_contract
        state = self._encode(parent, Slot.CONTINUATION, outcome.state, contract.continuation.state_type)
        if isinstance(outcome, WaitInput):
            InputWaitCoordinator.open(self.graph, parent, outcome.wait_spec, contract.input_wait, self.interaction)
            parent.state_contract = state_contract
            parent.continuation = state
            return
        requests = outcome.requests if isinstance(outcome, CallGroup) else (outcome,)
        existing_calls = {child.call_key: child for child in self.children(parent, parent.step_index)}
        if existing_calls and (set(existing_calls) != {r.key for r in requests} or state != parent.continuation):
            raise ValueError("conflicting replay of CALL group")
        parent.state_contract = state_contract
        parent.continuation = state
        self._remember(parent, Slot.CONTINUATION, outcome.state)
        for request in requests:
            if request.target not in contract.calls:
                raise TypeError("undeclared CALL target")
            existing = existing_calls.get(request.key)
            if existing is not None:
                if (existing.node_id != request.target.node_id or
                        existing.input != self._encode(existing, Slot.INPUT, request.input, request.target.input_type, caller=parent)):
                    raise ValueError("conflicting replay of CALL key")
                continue
            instance = PlanInstanceId(f"call-{len(self.graph.records)}")
            if self.protected is not None and any(r.plan_instance_id == instance for r in self.graph.records.values()):
                raise RestoreFailure("protected CALL instance already exists")
            child = self.allocate(request.target.node_id, instance)
            child.caller_invocation_id = parent.invocation_id
            child.caller_step = parent.step_index
            child.call_key = request.key
            child.input = self._encode(child, Slot.INPUT, request.input, request.target.input_type, caller=parent)
            self._remember(child, Slot.INPUT, request.input)
        parent.status = Status.WAITING_CALLS

    def ready(self):
        records = self.graph.records
        changed = True
        while changed:
            changed = False
            for record in records.values():
                if self.graph.join_complete(record):
                    changed = True
                    previous = (record.attempt_counter, record.plan_revision, record.step_index)
                    record.step_index += 1
                    record.step_attempts = 0
                    record.status = Status.READY
                    self._refresh(record, Slot.INPUT, Slot.CONTINUATION, previous=previous)
                if record.status != Status.READY:
                    continue
                failed = next((records[key] for key in record.dependency_bindings
                               if records[key].status in (Status.FAILED, Status.CANCELLED)), None)
                if failed is not None:
                    changed = True
                    record.status = Status.FAILED
                    record.attempt_counter = max(record.attempt_counter, 1)
                    node = self.plan.nodes[record.node_id].node
                    if not isinstance(node, (PythonNode, ResumablePythonNode)):
                        raise TypeError("unsupported invocation binding")
                    record.diagnostics += (ExecutionDiagnostic(
                        identity=record.identity(), phase=node.phase, pass_number=self.graph.pass_number,
                        level=0, timestamp=time(), code=ExecutionEventCode.NODE_FINISHED,
                        severity=ExecutionSeverity.ERROR, status=NodeStatus.FAILED,
                        message=f"prerequisite {failed.invocation_id} ended with {failed.status}",
                    ),)
        return tuple(r for r in records.values() if r.status == Status.READY and
                     all(records[k].status == Status.SUCCEEDED for k in r.dependency_bindings))

    def view(self, record: InvocationRecord):
        outputs: dict[NodeId, OutputRecord[BaseModel]] = {}
        for key in record.dependency_bindings:
            dep = self.graph.records[key]
            contract = self.plan.registrations[dep.node_id].contract
            outputs[dep.node_id] = OutputRecord[BaseModel](
                identity=dep.identity(), contract_id=dep.contract_id, contract_version=dep.version,
                output=self.payload(dep, Slot.TERMINAL, contract.output_type), reads=dep.reads, domain_reads=dep.domain_reads,
            )
        contract = self.plan.registrations[record.node_id].contract
        return PublishedDAGReadView(record.node_id, contract.reads, self.plan.registrations, outputs, record.execution_id)

    def event(self, parent: InvocationRecord) -> CallResults:
        step = self.protected.return_step(self.graph, parent) if self.protected is not None else parent.step_index - 1
        children = self.children(parent, step)
        if self.protected is not None and (not children or any(
            child.status not in (Status.SUCCEEDED, Status.FAILED, Status.CANCELLED) for child in children
        )):
            raise RestoreFailure("protected resume requires a complete CALL group")
        entries: list[ReturnedCall] = []
        calls = self.plan.registrations[parent.node_id].contract.calls
        for child in children:
            if child.call_key is None:
                raise ValueError("missing return address")
            target = next(t for t in calls if t.node_id == child.node_id)
            if child.status == Status.SUCCEEDED:
                result = CallSuccess(self.payload(child, Slot.TERMINAL, target.output_type))
            elif child.status == Status.CANCELLED:
                result = CallCancelled()
            elif child.error_index is not None:
                error_type = error_variant(target.error_types, child.error_index)
                result = CallFailure(self.payload(child, Slot.TERMINAL, error_type))
            else:
                result = CallRuntimeFailure(child.identity())
            entries.append(ReturnedCall(child.call_key, target, result))
        return CallResults(tuple(entries))
