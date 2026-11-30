"""Composition of independent test-only write families."""
from app.application.engine.registration.nodeRegistry import NodeRegistry
from tests.lifecycle.support.nodes.patchSet.registration import ASSEMBLE_PATCH_SET_CONTRACT as ASSEMBLE_PATCH_SET_CONTRACT, register_mock_assemble_patch_set
from tests.lifecycle.support.nodes.snapshot.registration import APPLY_SNAPSHOT_CONTRACT as APPLY_SNAPSHOT_CONTRACT, register_mock_apply_snapshot


def register_mock_write_leaves(registry: NodeRegistry) -> None:
    register_mock_assemble_patch_set(registry)
    register_mock_apply_snapshot(registry)
