from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

from pydantic import BaseModel, TypeAdapter

from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractIdValue, ContractVersion, ContractVersionValue, NodeId, NodeIdValue


if TYPE_CHECKING:
    from app.application.engine.contracts.invocation.nodeStep import CallRequest


def error_classes(value: object) -> tuple[type[NodeError], ...]:
    if not isinstance(value, tuple):
        raise TypeError("error_types must be an immutable tuple of NodeError classes")
    classes = tuple(cast(tuple[object, ...], value))
    for model in classes:
        if not isinstance(model, type) or not issubclass(model, NodeError) or model is NodeError:
            raise TypeError("error_types must contain concrete NodeError classes")
    return cast(tuple[type[NodeError], ...], classes)


@dataclass(frozen=True)
class TargetSignature:
    node_id: NodeId
    contract_id: ContractId
    version: ContractVersion
    input_type: type[BaseModel]
    output_type: type[BaseModel]
    error_types: tuple[type[NodeError], ...]

    def matches(self, candidate: "TargetSignature") -> bool:
        """Match the declared signature without invoking a supplied target's equality."""
        return (type(candidate) is type(self)
                and type(candidate.node_id) is str and self.node_id == candidate.node_id
                and type(candidate.contract_id) is str and self.contract_id == candidate.contract_id
                and type(candidate.version) is str and self.version == candidate.version
                and self.input_type is candidate.input_type and self.output_type is candidate.output_type
                and type(candidate.error_types) is tuple
                and len(self.error_types) == len(candidate.error_types)
                and all(a is b for a, b in zip(self.error_types, candidate.error_types, strict=True)))


@dataclass(frozen=True)
class CallTarget[I: BaseModel, O: BaseModel, E: NodeError](TargetSignature):
    input_type: type[I]
    output_type: type[O]
    error_types: tuple[type[E], ...]

    def request(self, key: CallKey, input: I) -> CallRequest[I, O, E]:
        from app.application.engine.contracts.invocation.nodeStep import CallRequest
        return CallRequest(key, self, input)

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", TypeAdapter(NodeIdValue).validate_python(self.node_id))
        object.__setattr__(self, "contract_id", TypeAdapter(ContractIdValue).validate_python(self.contract_id))
        object.__setattr__(self, "version", TypeAdapter(ContractVersionValue).validate_python(self.version))
        object.__setattr__(self, "error_types", error_classes(self.error_types))
        for model in (self.input_type, self.output_type):
            TypeAdapter(type[BaseModel]).validate_python(model)
