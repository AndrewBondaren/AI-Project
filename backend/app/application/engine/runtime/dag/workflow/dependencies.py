"""Match invocation dependencies to their published results."""

from typing import TYPE_CHECKING

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status
from app.dataModel.engine.dag.records import OutputRecord

if TYPE_CHECKING:
    from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator


def prior_outputs(state: ExecutionState, plan: ExecutionPlan, root: NodeId) -> tuple[OutputRecord[BaseModel], ...]:
    catalog = state.catalog.capture()
    earlier: list[OutputRecord[BaseModel]] = []
    for node in plan.prior_phase_dependencies(root):
        prior_output = catalog.record(node, plan.registrations[node].contract)
        if prior_output is None:
            raise RestoreFailure(f"missing prior-phase output for '{node}'")
        earlier.append(prior_output)
    return tuple(earlier)


type PriorBinding = tuple[InvocationRecord, str, OutputRecord[BaseModel]]


def _snapshot(source: OutputRecord[BaseModel]) -> OutputRecord[BaseModel]:
    # Read the caller's properties once. Admission of nested metadata also applies to model_copy instances.
    try:
        return OutputRecord[BaseModel](
            identity=source.identity, contract_id=source.contract_id, contract_version=source.contract_version,
            output=source.output, reads=source.reads, domain_reads=source.domain_reads,
        )
    except (AttributeError, TypeError, ValueError) as exc:
        raise RestoreFailure("invalid prior-phase output") from exc


def prepare_bindings(owner: "InvocationCoordinator", outputs: tuple[OutputRecord[BaseModel], ...]) -> tuple[PriorBinding, ...]:
    if not outputs:
        return ()
    allowed = set(owner.plan.prior_phase_dependencies(owner.graph.records[owner.graph.root].node_id))
    bindings: list[PriorBinding] = []
    for source in outputs:
        output = _snapshot(source)
        record, wire = prior_binding(owner, allowed, output)
        allowed.remove(record.node_id)
        bindings.append((record, wire, output))
    return tuple(bindings)


def prior_binding(owner: "InvocationCoordinator", allowed: set[NodeId],
                  output: OutputRecord[BaseModel]) -> tuple[InvocationRecord, str]:
    graph = owner.graph
    identity = output.identity
    record = graph.records.get(identity.invocation_id)
    if (record is None or record.node_id not in allowed or identity.execution_id != graph.execution_id
            or record.plan_instance_id != graph.records[graph.root].plan_instance_id or record.node_id != identity.node_id):
        raise RestoreFailure("output is not from a prior-phase dependency of this root")
    contract = owner.plan.registrations[record.node_id].contract
    if (output.contract_id, output.contract_version) != (contract.contract_id, contract.version):
        raise RestoreFailure("prior-phase output contract mismatch")
    if not record.accepts_reads(output.reads):
        raise RestoreFailure("foreign dependency read in prior-phase output")
    if owner.protected is not None and record.status != Status.SUCCEEDED:
        raise RestoreFailure("prior-phase output lacks protected producer evidence")
    if record.status not in (Status.READY, Status.SUCCEEDED):
        raise RestoreFailure("prior-phase invocation cannot accept a published result")
    terminal = owner.encode_slot(record, Slot.TERMINAL, output.output, contract.output_type)
    if record.status == Status.SUCCEEDED and (
        record.identity() != identity or record.terminal != terminal
        or record.reads != output.reads or record.domain_reads != output.domain_reads
    ):
        raise RestoreFailure("conflicting prior-phase output")
    return record, terminal


def bound_dependencies(graph: InvocationGraph, plan: ExecutionPlan,
                       record: InvocationRecord) -> tuple[InvocationRecord, ...]:
    if not graph.owns(record):
        raise RestoreFailure("foreign invocation consumer")
    expected = plan.nodes[record.node_id].node.deps
    if len(expected) != len(record.dependency_bindings):
        raise RestoreFailure("dependency bindings changed")
    bound: list[InvocationRecord] = []
    for node, key in zip(expected, record.dependency_bindings, strict=True):
        dep = graph.records.get(key)
        if (dep is None or not graph.owns(dep) or dep.invocation_id != key
                or dep.plan_instance_id != record.plan_instance_id or dep.node_id != node):
            raise RestoreFailure("foreign dependency binding")
        bound.append(dep)
    return tuple(bound)


def view(owner: "InvocationCoordinator", record: InvocationRecord) -> PublishedDAGReadView:
    outputs: dict[NodeId, OutputRecord[BaseModel]] = {}
    for dep in bound_dependencies(owner.graph, owner.plan, record):
        contract = owner.plan.registrations[dep.node_id].contract
        outputs[dep.node_id] = OutputRecord[BaseModel](
            identity=dep.identity(), contract_id=dep.contract_id, contract_version=dep.version,
            output=owner.payload(dep, Slot.TERMINAL, contract.output_type), reads=dep.reads, domain_reads=dep.domain_reads,
        )
    contract = owner.plan.registrations[record.node_id].contract
    return PublishedDAGReadView(record.node_id, contract.reads, owner.plan.registrations, outputs, record.execution_id)
