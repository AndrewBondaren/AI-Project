from pydantic import BaseModel

from app.dataModel.engine.dag.identity import CallKey, InvocationId
from app.dataModel.engine.dag.invocations.callBinding import binding_issues

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.runtime.invocations.calls.join import check_joins
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues, error_variant
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.dag.workflow.dependencies import bound_dependencies
from app.application.engine.runtime.invocations.recovery.restoredOutputs import validate_outputs
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationSlot as Slot, InvocationStatus, RegisteredContract


def _read[T: BaseModel](protected: ProtectedValues | None, record: InvocationRecord,
                        slot: Slot, expected: type[T]) -> T:
    wire = slot.require(record)
    if protected is not None:
        return protected.decode(record, slot, wire, expected)
    return expected.model_validate_json(wire)


def admit_records(plan: ExecutionPlan, graph: InvocationGraph, protected: ProtectedValues | None) -> None:
    if protected is not None:
        protected.check_graph(graph, restoring=True)
    for record in graph.records.values():
        registration = plan.registrations.get(record.node_id)
        if not registration or (registration.contract.contract_id, registration.contract.version) != (
            record.contract_id, record.version
        ):
            raise RestoreFailure("invocation contract changed")
        plan.require_standard(record.node_id)


class CheckpointCodec:
    @staticmethod
    def registry(plan: ExecutionPlan) -> tuple[RegisteredContract, ...]:
        return tuple(RegisteredContract(node_id=node, contract_id=c.contract_id, version=c.version,
                                       input_wait=(c.input_wait.contract_id, c.input_wait.version) if c.input_wait else None,
                                       continuation=(c.continuation.contract_id, c.continuation.version)
                                       if c.continuation else None)
                     for node in sorted(plan.registrations) for c in (plan.registrations[node].contract,))

    @staticmethod
    def encode(graph: InvocationGraph) -> bytes:
        return graph.model_dump_json().encode()

    @classmethod
    async def restore(cls, blob: bytes, plan: ExecutionPlan, *, protected: ProtectedValues | None = None,
                      invocation_limit: int | None = None) -> InvocationGraph:
        """Standalone restore. Execution routes must admit the decoded graph before lifecycle."""
        graph = cls.decode(blob, plan, protected=protected)
        if invocation_limit is not None:
            graph.require_capacity(invocation_limit)
        await validate_outputs(graph, plan, protected)
        return graph

    @staticmethod
    def decode(blob: bytes, plan: ExecutionPlan, *, protected: ProtectedValues | None = None) -> InvocationGraph:
        try:
            graph = InvocationGraph.model_validate_json(blob)
            if graph.registry != CheckpointCodec.registry(plan):
                raise ValueError("registered contracts changed")
            if graph.root not in graph.records:
                raise ValueError("missing root invocation")
            try:
                admit_records(plan, graph, protected)
            except TypeError as exc:
                raise RestoreFailure("incompatible invocation role", issues=binding_issues(graph)) from exc
            except ValueError as exc:
                if isinstance(exc, RestoreFailure) and exc.issues:
                    raise
                raise RestoreFailure(str(exc), issues=binding_issues(graph)) from exc
            if protected is None:
                check_joins(graph)
            dispatches: set[tuple[InvocationId, int, CallKey]] = set()
            for key, record in graph.records.items():
                contract = plan.registrations[record.node_id].contract
                if key != record.invocation_id or not graph.owns(record):
                    raise ValueError("incompatible invocation address")
                if record.input is not None:
                    _read(protected, record, Slot.INPUT, contract.input_type)
                if record.continuation is not None:
                    continuation = contract.continuation
                    if continuation is None or (continuation.contract_id, continuation.version) != record.state_contract:
                        raise ValueError("continuation contract changed")
                    _read(protected, record, Slot.CONTINUATION, continuation.state_type)
                if record.status == InvocationStatus.SUCCEEDED:
                    if record.terminal is None:
                        raise ValueError("missing terminal output")
                    _read(protected, record, Slot.TERMINAL, contract.output_type)
                if record.error_index is not None:
                    if record.terminal is None:
                        raise ValueError("missing terminal error")
                    error_type = error_variant(contract.error_types, record.error_index)
                    _read(protected, record, Slot.TERMINAL, error_type)
                if record.caller_invocation_id is not None:
                    parent = graph.records[record.caller_invocation_id]
                    if record.call_key is None or record.caller_step is None or record.caller_step > parent.step_index:
                        raise ValueError("invalid caller continuation")
                    dispatch = (parent.invocation_id, record.caller_step, record.call_key)
                    if dispatch in dispatches or parent.plan_instance_id == record.plan_instance_id:
                        raise ValueError("duplicate or unscoped dispatch")
                    dispatches.add(dispatch)
                    if not any(t.node_id == record.node_id for t in plan.registrations[parent.node_id].contract.calls):
                        raise ValueError("undeclared persisted CALL")
                elif record.call_key is not None or record.caller_step is not None:
                    raise ValueError("partial caller binding")
                bound_dependencies(graph, plan, record)
                if not record.accepts_reads(record.reads):
                    raise ValueError("foreign dependency read")
            InputWaitCoordinator.restore(graph, plan)
            return graph
        except RestoreFailure as exc:
            raise RestoreFailure("invalid invocation checkpoint", issues=exc.issues) from exc
        except (ValueError, KeyError, IndexError) as exc:
            raise RestoreFailure("invalid invocation checkpoint") from exc
