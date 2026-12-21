from enum import Enum, StrEnum
from functools import cache
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator

from app.dataModel.engine.dag.diagnostics import ExecutionDiagnostic
from app.dataModel.engine.dag.identity import (
    CallKeyValue, ContractIdValue, ContractVersionValue, ExecutionIdValue, ExecutionIdentity,
    InvocationId, NodeIdValue, PlanInstanceIdValue, PlanRevisionValue,
)
from app.dataModel.engine.dag.invocations.inputWait import InteractionOwner, SavedWait
from app.dataModel.engine.dag.invocations.policy import IDENTITY_REQUIRED_BY_DEFAULT
from app.dataModel.engine.dag.identity import WaitId
from app.dataModel.engine.dag.records import DependencyRead, DomainReadEvidence
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.fields.fieldRef import FieldRef
from app.dataModel.fields.validatedFieldPath import ValidatedFieldPath


class InvocationStatus(StrEnum):
    READY = "READY"
    RUNNING = "RUNNING"
    WAITING_INPUT = "WAITING_INPUT"
    WAITING_CALLS = "WAITING_CALLS"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    @property
    def is_terminal(self) -> bool:
        return self in (InvocationStatus.SUCCEEDED, InvocationStatus.FAILED, InvocationStatus.CANCELLED)


class ExecutionResponseStatus(StrEnum):
    COMPLETED = "COMPLETED"


type ExecutionCheckpointStatus = InvocationStatus | ExecutionResponseStatus


class _ResolveResultWire(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ok: bool
    data: JsonValue = None
    error: str | None = None


class CompletedOutcome(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    status: Literal["COMPLETED"] = "COMPLETED"
    result_json: str

    @field_validator("result_json")
    @classmethod
    def validate_result(cls, value: str) -> str:
        _ResolveResultWire.model_validate_json(value)
        return value


class FailedOutcome(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    status: Literal["FAILED"] = "FAILED"
    diagnostic: str


type StopOutcome = CompletedOutcome | FailedOutcome


class ExecutionStopIntent(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    store_id: UUID
    execution_id: ExecutionIdValue
    stop_revision: int = Field(gt=0)
    outcome: StopOutcome = Field(discriminator="status")


class InvocationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, validate_assignment=True)
    execution_id: ExecutionIdValue
    invocation_id: InvocationId
    node_id: NodeIdValue
    plan_instance_id: PlanInstanceIdValue
    caller_invocation_id: InvocationId | None = None
    caller_step: int | None = Field(default=None, ge=0)
    call_key: CallKeyValue | None = None
    contract_id: ContractIdValue
    version: ContractVersionValue
    input: str | None = None
    state_contract: tuple[ContractIdValue, ContractVersionValue] | None = None
    continuation: str | None = None
    step_index: int = Field(default=0, ge=0)
    status: InvocationStatus = InvocationStatus.READY
    plan_revision: PlanRevisionValue
    step_attempts: int = Field(default=0, ge=0)
    attempt_counter: int = Field(default=0, ge=0)
    dependency_bindings: tuple[InvocationId, ...] = ()
    diagnostics: tuple[ExecutionDiagnostic, ...] = ()
    gate_task: str | None = None
    gate_reason: str | None = None
    terminal: str | None = None
    error_index: int | None = Field(default=None, ge=0)
    reads: tuple[DependencyRead, ...] = ()
    domain_reads: tuple[DomainReadEvidence, ...] = ()

    def accepts_reads(self, reads: tuple[DependencyRead, ...]) -> bool:
        return all(read.result is None or (
            read.result.execution_id == self.execution_id and read.result.invocation_id in self.dependency_bindings
        ) for read in reads)

    def terminal_payload(self) -> str:
        return InvocationSlot.TERMINAL.require(self)

    def identity(self) -> ExecutionIdentity:
        return ExecutionIdentity(execution_id=self.execution_id, invocation_id=self.invocation_id,
                                 node_id=self.node_id, attempt=self.attempt_counter, plan_revision=self.plan_revision)


class InvocationSlot(Enum):
    INPUT = FieldRef[InvocationRecord, str | None](lambda: InvocationRecord, lambda r: r.input)
    CONTINUATION = FieldRef[InvocationRecord, str | None](lambda: InvocationRecord, lambda r: r.continuation)
    TERMINAL = FieldRef[InvocationRecord, str | None](lambda: InvocationRecord, lambda r: r.terminal)

    @property
    def field(self) -> FieldRef[InvocationRecord, str | None]:
        return self.value

    @property
    @cache
    def path(self) -> ValidatedFieldPath:
        return CheckedPath.root(InvocationRecord).field(self.field).freeze()

    def require(self, record: InvocationRecord) -> str:
        wire = self.field.select(record)
        if wire is None:
            raise ValueError(f"missing {self.name.lower()} payload")
        return wire


class RegisteredContract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)
    node_id: NodeIdValue
    contract_id: ContractIdValue
    version: ContractVersionValue
    continuation: tuple[ContractIdValue, ContractVersionValue] | None
    input_wait: tuple[ContractIdValue, ContractVersionValue] | None = None


class InvocationGraph(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    execution_id: ExecutionIdValue
    identity_required: bool = IDENTITY_REQUIRED_BY_DEFAULT
    revision: PlanRevisionValue
    root: InvocationId
    initial_task: str | None = None
    session: str | None = None
    response: str | None = None
    interaction_owner: InteractionOwner | None = None
    waits: dict[WaitId, SavedWait] = Field(default_factory=dict[WaitId, SavedWait])
    cancellation: str | None = None
    failure: str | None = None
    waiting_for_input: bool = False
    pass_number: int = Field(default=0, ge=0)
    registry: tuple[RegisteredContract, ...]
    records: dict[InvocationId, InvocationRecord]

    def owns(self, record: InvocationRecord) -> bool:
        return self.records.get(record.invocation_id) is record

    def invalidated(self, instance: PlanInstanceIdValue, reusable: set[InvocationId]) -> set[InvocationId]:
        local = tuple(r for r in self.records.values() if r.plan_instance_id == instance)
        pending = {r.invocation_id for r in local if r.invocation_id not in reusable}
        while True:
            affected = {r.invocation_id for r in local if any(
                read.result and read.result.invocation_id in pending for read in r.reads
            )}
            if affected.issubset(pending):
                return pending
            pending.update(affected)

    def require_capacity(self, limit: int, *, additional: int = 0) -> None:
        if len(self.records) + additional > limit:
            raise ValueError("invocation limit exceeded")

    def checkpoint_status(self) -> ExecutionCheckpointStatus:
        if self.cancellation is not None:
            return InvocationStatus.CANCELLED
        if self.failure is not None:
            return InvocationStatus.FAILED
        if self.response is not None:
            return ExecutionResponseStatus.COMPLETED
        if self.waiting_for_input:
            return InvocationStatus.WAITING_INPUT
        return self.records[self.root].status

    def cancel_wait(self, child: InvocationRecord) -> None:
        if child.caller_invocation_id is None or child.status != InvocationStatus.WAITING_INPUT:
            raise ValueError("cancellation requires a child waiting for input")
        child.status = InvocationStatus.CANCELLED
        if self.join_complete(self.records[child.caller_invocation_id]):
            self.waiting_for_input = False

    def accepted_wait(self, record: InvocationRecord) -> SavedWait | None:
        return next((wait for wait in self.waits.values() if wait.invocation_id == record.invocation_id
                     and wait.step_index + 1 == record.step_index and wait.accepted is not None), None)

    def call_children(self, caller: InvocationRecord, step: int) -> tuple[InvocationRecord, ...]:
        return tuple(child for child in self.records.values()
                     if child.caller_invocation_id == caller.invocation_id and child.caller_step == step)

    def group_complete(self, caller: InvocationRecord, step: int) -> bool:
        children = self.call_children(caller, step)
        return bool(children) and all(child.status.is_terminal for child in children)

    def join_complete(self, caller: InvocationRecord) -> bool:
        return caller.status == InvocationStatus.WAITING_CALLS and self.group_complete(caller, caller.step_index)
