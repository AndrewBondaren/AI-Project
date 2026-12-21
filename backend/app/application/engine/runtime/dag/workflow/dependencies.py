"""Match invocation dependencies to their published results."""

from typing import TYPE_CHECKING

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot as Slot, InvocationStatus as Status
from app.dataModel.engine.dag.records import OutputRecord

if TYPE_CHECKING:
    from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator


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


def view(owner: "InvocationCoordinator", record: InvocationRecord) -> PublishedDAGReadView:
    outputs: dict[NodeId, OutputRecord[BaseModel]] = {}
    for key in record.dependency_bindings:
        dep = owner.graph.records[key]
        contract = owner.plan.registrations[dep.node_id].contract
        outputs[dep.node_id] = OutputRecord[BaseModel](
            identity=dep.identity(), contract_id=dep.contract_id, contract_version=dep.version,
            output=owner.payload(dep, Slot.TERMINAL, contract.output_type), reads=dep.reads, domain_reads=dep.domain_reads,
        )
    contract = owner.plan.registrations[record.node_id].contract
    return PublishedDAGReadView(record.node_id, contract.reads, owner.plan.registrations, outputs, record.execution_id)
