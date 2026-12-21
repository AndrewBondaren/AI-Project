from dataclasses import dataclass
from types import MappingProxyType
from collections.abc import Collection, Mapping

from app.dataModel.engine.dag.identity import InvocationId, NodeId, PlanInstanceId, invocation_id, validate_plan_instance


@dataclass(frozen=True)
class PlanInstance:
    id: PlanInstanceId
    bindings: Mapping[NodeId, InvocationId]

    @classmethod
    def bind(cls, instance: PlanInstanceId, nodes: Collection[NodeId]) -> "PlanInstance":
        instance = validate_plan_instance(instance)
        return cls(instance, MappingProxyType({node: invocation_id(instance, node) for node in nodes}))
