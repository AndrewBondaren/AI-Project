"""Explicit test-only mixed parents and their versioned continuations."""
from typing import Never

from app.application.engine.contracts.invocation.continuationContract import ContinuationContract
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.dataModel.engine.dag.identity import ContractId, ContractVersion
from app.dataModel.engine.nodes.snapshot.errors import SnapshotOperationCancelledNodeError, SnapshotPublicNodeError
from tests.lifecycle.support.nodes.writeChanges.prepareTimeLifecycleChangesNode import LIFECYCLE_TARGET, TIME_TARGET, PrepareTimeLifecycleChangesNode
from tests.lifecycle.support.nodes.writeChanges.writeTimeLifecycleChangesNode import APPLY_TARGET, ASSEMBLE_TARGET, PREPARE_TARGET, WriteTimeLifecycleChangesNode
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, TimeLifecyclePrepareState, TimeLifecycleWriteOutput, TimeLifecycleWriteState

PREPARE_CHANGES_CONTRACT = NodeContract[TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, Never](
    input_type=TimeLifecycleChangesInput, output_type=TimeLifecyclePrepareOutput,
    contract_id=PREPARE_TARGET.contract_id, version=PREPARE_TARGET.version,
    reads=(), calls=(LIFECYCLE_TARGET, TIME_TARGET), error_types=(),
    continuation=ContinuationContract(ContractId("engine.write.mock_time_lifecycle.prepare_changes.state"),
                                      ContractVersion("1"), TimeLifecyclePrepareState),
)
WRITE_CHANGES_CONTRACT = NodeContract[
    TimeLifecycleChangesInput, TimeLifecycleWriteOutput, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError,
](
    input_type=TimeLifecycleChangesInput, output_type=TimeLifecycleWriteOutput,
    contract_id=ContractId("engine.write.mock_time_lifecycle.write_changes"), version=ContractVersion("1"),
    reads=(), calls=(PREPARE_TARGET, ASSEMBLE_TARGET, APPLY_TARGET),
    error_types=(SnapshotPublicNodeError, SnapshotOperationCancelledNodeError),
    continuation=ContinuationContract(ContractId("engine.write.mock_time_lifecycle.write_changes.state"),
                                      ContractVersion("1"), TimeLifecycleWriteState),
)


def register_time_lifecycle_write_orchestrators(registry: NodeRegistry) -> None:
    registry.register_resumable(PrepareTimeLifecycleChangesNode, PythonNodeExecutor, PREPARE_CHANGES_CONTRACT)
    registry.register_resumable(WriteTimeLifecycleChangesNode, PythonNodeExecutor, WRITE_CHANGES_CONTRACT)
