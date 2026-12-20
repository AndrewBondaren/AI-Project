# pyright: strict
from collections.abc import Mapping

from pydantic import BaseModel

from app.application.engine.nodeTypes.compiledNode import CompiledNode
from app.application.engine.nodeTypes.publicNode import PublicNode, PublicUsage
from app.application.engine.registration.nodeRegistration import NodeRegistration, TransactionNodeRegistration, transaction_only
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.errors.transactionGraphIssue import TransactionGraphCode as Code, TransactionGraphIssue
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


def validate_transaction_graph(
    nodes: Mapping[NodeId, CompiledNode[BaseModel, BaseModel, NodeError]],
    registrations: Mapping[NodeId, NodeRegistration[BaseModel, BaseModel, NodeError]],
) -> frozenset[NodeId]:
    """After ordinary signature and cycle checks, find every entry requiring B."""
    blocked = {key for key, reg in registrations.items() if transaction_only(reg.node_cls)}
    if not blocked:
        return frozenset()
    # A dual-use leaf can run alone, but its deps would also enter each transaction calling it.
    participants = {
        target.node_id for reg in registrations.values() if isinstance(reg, TransactionNodeRegistration)
        for target in reg.contract.calls if issubclass(registrations[target.node_id].node_cls, PublicNode)
    }
    errors = ValidatorAggregationHelper((TransactionGraphIssue,))
    parents: dict[NodeId, list[NodeId]] = {}
    for source, reg in registrations.items():
        for dependency in nodes[source].node.deps:
            parents.setdefault(dependency, []).append(source)
            if source in blocked or source in participants or dependency in blocked:
                errors.add(TransactionGraphIssue(Code.DEPENDENCY, source, dependency))
        for target in reg.contract.calls:
            parents.setdefault(target.node_id, []).append(source)
        if not isinstance(reg, TransactionNodeRegistration):
            for target in reg.contract.calls:
                other = registrations[target.node_id].node_cls
                if issubclass(other, PublicNode) and other.usage is PublicUsage.TRANSACTION:
                    errors.add(TransactionGraphIssue(Code.ORDINARY_CALL, source, target.node_id))
            continue
        for group in (reg.owner, *reg.participants):
            for target in group.targets:
                key = target.node_id
                child = registrations[key]
                leaf = child.node_cls
                if not issubclass(leaf, PublicNode):
                    errors.add(TransactionGraphIssue(Code.TARGET_ROLE, source, key))
                    continue
                if leaf.domain != group.domain:
                    errors.add(TransactionGraphIssue(Code.TARGET_DOMAIN, source, key))
                if leaf.usage is PublicUsage.STANDALONE:
                    errors.add(TransactionGraphIssue(Code.TARGET_USAGE, source, key))
                if child.contract.error_policy is not None or child.contract.retry_policy is not None:
                    errors.add(TransactionGraphIssue(Code.TARGET_POLICY, source, key))
    errors.raise_if_any(ValueError)
    pending = list(blocked)
    while pending:
        for parent in parents.get(pending.pop(), ()):
            if parent not in blocked:
                blocked.add(parent)
                pending.append(parent)
    return frozenset(blocked)
