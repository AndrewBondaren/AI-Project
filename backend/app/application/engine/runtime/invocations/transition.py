"""Isolate allocations and producer evidence until the coordinator accepts a transition."""

from collections.abc import Generator
from contextlib import contextmanager, nullcontext
from app.application.engine.contracts.invocation.executionStore import require_call_bindings

from app.application.engine.runtime.invocations.calls.slots import InvocationSlots
from app.application.engine.runtime.invocations.calls.dispatch import PreparedCall
from app.application.engine.runtime.invocations.calls.livePayloads import LivePayloads
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.dataModel.engine.dag.identity import InvocationId
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot, InvocationStatus


def append_history(record: InvocationRecord, effect: StepEffect) -> None:
    record.diagnostics += effect.diagnostics
    record.reads += effect.reads
    record.domain_reads += effect.domain_reads


def apply_call(record: InvocationRecord, effect: StepEffect, call: PreparedCall) -> None:
    if call.input_wire is not None:
        record.input = call.input_wire
    record.state_contract = call.binding
    record.continuation = call.state_wire
    record.accepted_call = call.group
    record.status = InvocationStatus.WAITING_CALLS
    append_history(record, effect)


def publish_return(slots: InvocationSlots, record: InvocationRecord, candidate: InvocationRecord) -> None:
    if candidate.status.is_terminal:
        candidate.accepted_call = None
    if slots.protected is not None:
        slots.graph.records[record.invocation_id] = candidate
        slots.protected.check_graph(slots.graph)
    record.input, record.terminal, record.error_index = candidate.input, candidate.terminal, candidate.error_index
    record.accepted_call = candidate.accepted_call
    record.reads, record.domain_reads, record.diagnostics = candidate.reads, candidate.domain_reads, candidate.diagnostics
    record.gate_task, record.gate_reason, record.status = candidate.gate_task, candidate.gate_reason, candidate.status


def reset(graph: InvocationGraph, pending: set[InvocationId], live: LivePayloads) -> None:
    for key in pending:
        record = graph.records[key]
        if record.attempt_counter:
            record.step_index += 1
        record.step_attempts = 0
        record.status = InvocationStatus.READY
        record.input = record.continuation = record.terminal = None
        for slot in InvocationSlot:
            live.discard(record, slot)
        record.state_contract = None
        record.accepted_call = None
        record.error_index = None
        record.gate_task = record.gate_reason = None
        record.reads = ()
        record.domain_reads = ()


@contextmanager
def stage(graph: InvocationGraph, protected: ProtectedValues | None) -> Generator[InvocationSlots]:
    if protected is not None:
        protected.check_graph(graph)
    else:
        require_call_bindings(graph)
    draft = graph.model_copy()
    # Existing records are shared for lookup. Replace a record before editing it.
    draft.records = graph.records.copy()
    with (protected.stage() if protected is not None else nullcontext(None)) as evidence:
        yield InvocationSlots(draft, evidence)
