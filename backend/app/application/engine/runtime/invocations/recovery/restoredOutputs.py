"""Validate successful outputs only after the execution route has been admitted."""

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationSlot, InvocationStatus


async def validate_outputs(graph: InvocationGraph, plan: ExecutionPlan, protected: ProtectedValues | None = None) -> None:
    for record in graph.records.values():
        contract = plan.registrations[record.node_id].contract
        if record.status == InvocationStatus.SUCCEEDED and contract.lifecycle is not None:
            try:
                wire = InvocationSlot.TERMINAL.require(record)
                value = (protected.decode(record, InvocationSlot.TERMINAL, wire, contract.output_type)
                         if protected is not None else contract.output_type.model_validate_json(wire))
                await contract.lifecycle.validate_restored(value)
            except Exception as exc:
                raise RestoreFailure(f"rejected restored output of {record.invocation_id}") from exc
