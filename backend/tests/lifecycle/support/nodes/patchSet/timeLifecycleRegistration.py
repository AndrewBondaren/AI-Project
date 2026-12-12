"""Explicit test-only registration for mixed assembly."""
from typing import Never

from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.dataModel.engine.dag.identity import ContractId, ContractVersion
from tests.lifecycle.support.nodes.patchSet.assembleTimeLifecyclePatchSetNode import AssembleTimeLifecyclePatchSetNode
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleAssembleOutput, TimeLifecycleAssemblyInput

ASSEMBLE_PATCH_SET_CONTRACT = NodeContract[TimeLifecycleAssemblyInput, TimeLifecycleAssembleOutput, Never](
    input_type=TimeLifecycleAssemblyInput, output_type=TimeLifecycleAssembleOutput,
    contract_id=ContractId("engine.patch.mock_time_lifecycle.assemble_patch_set"), version=ContractVersion("1"),
    reads=(), calls=(), error_types=(),
)


def register_time_lifecycle_assemble_patch_set(registry: NodeRegistry) -> None:
    registry.register_python(AssembleTimeLifecyclePatchSetNode, PythonNodeExecutor, ASSEMBLE_PATCH_SET_CONTRACT)
