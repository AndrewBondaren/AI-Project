"""Explicit test-only registration for the mock Snapshot leaf."""
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.dataModel.engine.dag.identity import ContractId, ContractVersion
from tests.lifecycle.support.nodes.patchSet.assemblePatchSetNode import AssemblePatchSetNode
from tests.lifecycle.support.nodes.snapshot.applySnapshotNode import ApplySnapshotNode
from tests.lifecycle.support.writeNodeContracts import (
    MockAssemblePatchSetInput, MockAssemblePatchSetOutput,
    MockApplySnapshotInput, MockApplySnapshotOutput,
    SnapshotOperationCancelledNodeError, SnapshotPublicNodeError,
)
from typing import Never


ASSEMBLE_PATCH_SET_CONTRACT: NodeContract[
    MockAssemblePatchSetInput, MockAssemblePatchSetOutput, Never,
] = NodeContract(
    MockAssemblePatchSetInput, MockAssemblePatchSetOutput,
    ContractId("engine.patch.mock_lifecycle.assemble_patch_set"), ContractVersion("1"), (),
    error_types=(),
)



def register_mock_assemble_patch_set(registry: NodeRegistry) -> None:
    registry.register_python(AssemblePatchSetNode, PythonNodeExecutor, ASSEMBLE_PATCH_SET_CONTRACT)
