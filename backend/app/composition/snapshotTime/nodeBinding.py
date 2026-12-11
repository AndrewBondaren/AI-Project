"""Explicit closed Time downstream registration; no production graph activation."""
from typing import Never
from app.application.engine.contracts.invocation.continuationContract import ContinuationContract
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.nodes.patchSet.assembleTimePatchSetNode import AssembleTimePatchSetNode
from app.application.engine.nodes.snapshot.applyTimeSnapshotNode import ApplyTimeSnapshotNode
from app.application.engine.nodes.time.writeTimeChangesNode import WriteTimeChangesNode, PREPARE_TARGET, ASSEMBLE_TARGET, APPLY_TARGET
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.composition.snapshotTime.contracts import TimePatchSet, TimePatchSetAssemblyInput, TimeSnapshotApplyResult
from app.composition.snapshotTime.nodeContracts import TimeAssemblePatchSetOutput, TimeWriteChangesInput, TimeWriteChangesOutput, TimeWriteChangesState
from app.dataModel.engine.dag.identity import ContractId, ContractVersion
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError, SnapshotOperationCancelledNodeError

ASSEMBLE_TIME_CONTRACT = NodeContract[TimePatchSetAssemblyInput, TimeAssemblePatchSetOutput, Never](
    TimePatchSetAssemblyInput, TimeAssemblePatchSetOutput, ASSEMBLE_TARGET.contract_id, ASSEMBLE_TARGET.version, (), error_types=())
APPLY_TIME_CONTRACT = NodeContract[TimePatchSet, TimeSnapshotApplyResult, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError](
    TimePatchSet, TimeSnapshotApplyResult, APPLY_TARGET.contract_id, APPLY_TARGET.version, (),
    error_types=(SnapshotPublicNodeError, SnapshotOperationCancelledNodeError))
WRITE_TIME_CONTRACT = NodeContract[TimeWriteChangesInput, TimeWriteChangesOutput, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError](
    TimeWriteChangesInput, TimeWriteChangesOutput, ContractId("engine.write.time.write_changes"), ContractVersion("1"), (),
    calls=(PREPARE_TARGET, ASSEMBLE_TARGET, APPLY_TARGET), error_types=(SnapshotPublicNodeError, SnapshotOperationCancelledNodeError),
    continuation=ContinuationContract(ContractId("engine.write.time.write_changes.state"), ContractVersion("1"), TimeWriteChangesState))


def register_time_write_nodes(registry: NodeRegistry) -> None:
    registry.register_python(AssembleTimePatchSetNode, PythonNodeExecutor, ASSEMBLE_TIME_CONTRACT)
    registry.register_python(ApplyTimeSnapshotNode, PythonNodeExecutor, APPLY_TIME_CONTRACT)
    registry.register_resumable(WriteTimeChangesNode, PythonNodeExecutor, WRITE_TIME_CONTRACT)
