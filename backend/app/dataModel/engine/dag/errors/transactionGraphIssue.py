from dataclasses import dataclass
from enum import Enum

from app.dataModel.engine.dag.identity import NodeId


class TransactionGraphCode(Enum):
    ORDINARY_CALL = "ordinary_call"
    DEPENDENCY = "dependency"
    TARGET_ROLE = "target_role"
    TARGET_DOMAIN = "target_domain"
    TARGET_USAGE = "target_usage"
    TARGET_POLICY = "target_policy"


@dataclass(frozen=True)
class TransactionGraphIssue:
    code: TransactionGraphCode
    caller: NodeId
    target: NodeId
