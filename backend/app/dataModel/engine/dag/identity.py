"""DAG execution identifiers, not world entity IDs. SoT: tz_engine_node_context §6."""

from typing import Annotated, NewType

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter


NodeId = NewType("NodeId", str)
DomainId = NewType("DomainId", str)
ExecutionId = NewType("ExecutionId", str)
InvocationId = NewType("InvocationId", str)
PlanInstanceId = NewType("PlanInstanceId", str)
CallKey = NewType("CallKey", str)
WaitId = NewType("WaitId", str)
ContractId = NewType("ContractId", str)
ContractVersion = NewType("ContractVersion", str)
PlanRevision = NewType("PlanRevision", str)
DomainRevision = NewType("DomainRevision", str)

_SEPARATOR = "/"


def _instance_segment(value: PlanInstanceId) -> PlanInstanceId:
    # Only the first separator belongs to the address. Node IDs may contain more.
    if _SEPARATOR in value:
        raise ValueError("plan instance contains the invocation separator")
    return value


_IDENTIFIER = StringConstraints(strict=True, min_length=1, pattern=r"^\S(?:.*\S)?$")
type InvocationIdValue = Annotated[InvocationId, _IDENTIFIER]
type PlanInstanceIdValue = Annotated[PlanInstanceId, _IDENTIFIER, AfterValidator(_instance_segment)]
type CallKeyValue = Annotated[CallKey, _IDENTIFIER]
type WaitIdValue = Annotated[WaitId, _IDENTIFIER]
type Ordinal = Annotated[int, Field(strict=True, ge=0)]
type NodeIdValue = Annotated[NodeId, _IDENTIFIER]
type DomainIdValue = Annotated[DomainId, _IDENTIFIER]
type ExecutionIdValue = Annotated[ExecutionId, _IDENTIFIER]
type ContractIdValue = Annotated[ContractId, _IDENTIFIER]
type ContractVersionValue = Annotated[ContractVersion, _IDENTIFIER]
type PlanRevisionValue = Annotated[PlanRevision, _IDENTIFIER]
type DomainRevisionValue = Annotated[DomainRevision, _IDENTIFIER]
type Attempt = Annotated[int, Field(strict=True, gt=0)]

_INSTANCE = TypeAdapter[PlanInstanceId](PlanInstanceIdValue)
_NODE = TypeAdapter[NodeId](NodeIdValue)
_ORDINAL = TypeAdapter[int](Ordinal)


def root_plan_instance() -> PlanInstanceId:
    return PlanInstanceId("root")


def call_plan_instance(ordinal: Ordinal) -> PlanInstanceId:
    return PlanInstanceId(f"call-{_ORDINAL.validate_python(ordinal)}")


def pass_plan_instance(pass_number: Ordinal) -> PlanInstanceId:
    return PlanInstanceId(f"pass-{_ORDINAL.validate_python(pass_number)}")


def validate_plan_instance(instance: PlanInstanceId) -> PlanInstanceId:
    return _INSTANCE.validate_python(instance)


def invocation_id(instance: PlanInstanceId, node: NodeId) -> InvocationId:
    return InvocationId(f"{validate_plan_instance(instance)}{_SEPARATOR}{_NODE.validate_python(node)}")


class ExecutionIdentity(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, revalidate_instances="always")

    execution_id: ExecutionIdValue
    invocation_id: InvocationIdValue
    node_id: NodeIdValue
    attempt: Attempt
    plan_revision: PlanRevisionValue

    @property
    def result_key(self) -> tuple[ExecutionId, InvocationId, int]:
        """Plan revision is provenance, not part of the result's address."""
        return self.execution_id, self.invocation_id, self.attempt
