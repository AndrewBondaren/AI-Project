"""Explicit test-only registration for mixed Snapshot apply."""
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.dataModel.engine.dag.identity import ContractId, ContractVersion
from app.dataModel.engine.nodes.snapshot.errors import SnapshotOperationCancelledNodeError, SnapshotPublicNodeError
from tests.lifecycle.support.nodes.snapshot.applyTimeLifecycleSnapshotNode import ApplyTimeLifecycleSnapshotNode
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecyclePatchSet, TimeLifecycleSnapshotApplyResult

APPLY_SNAPSHOT_CONTRACT = NodeContract[
    TimeLifecyclePatchSet, TimeLifecycleSnapshotApplyResult, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError,
](
    input_type=TimeLifecyclePatchSet, output_type=TimeLifecycleSnapshotApplyResult,
    contract_id=ContractId("engine.snapshot.mock_time_lifecycle.apply_snapshot"), version=ContractVersion("1"),
    reads=(), calls=(), error_types=(SnapshotPublicNodeError, SnapshotOperationCancelledNodeError),
)


def register_time_lifecycle_apply_snapshot(registry: NodeRegistry) -> None:
    registry.register_python(ApplyTimeLifecycleSnapshotNode, PythonNodeExecutor, APPLY_SNAPSHOT_CONTRACT)
