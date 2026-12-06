"""Time registry compatibility through JSON and in-memory session restore."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.nodes.time.timeSettings.registration import register_time_settings_nodes
from app.application.engine.nodes.time.timeSettings import prepareWorldTimeSettingsChangesNode as parent
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.dag.lifecycle.executionSnapshotService import ExecutionSnapshotService
from app.application.engine.runtime.invocations.sessionFrame import SessionFrame
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision, ContractVersion


class TimeSessionCompatibilityTests(unittest.IsolatedAsyncioTestCase):
    def registry(self, include_time, change=None):
        original = NodeRegistry()
        if include_time:
            register_time_settings_nodes(original)
        result = NodeRegistry()
        for entry in original.graph_registrations():
            contract = entry.contract
            if entry.node_id == parent.PrepareWorldTimeSettingsChangesNode.id:
                if change == "node":
                    contract = replace(contract, version=ContractVersion("future"))
                elif change == "continuation":
                    contract = replace(contract, continuation=replace(contract.continuation, version=ContractVersion("future")))
            register = result.register_resumable if contract.continuation else result.register_python
            register(entry.node_cls, entry.executor_cls, contract)
        return result

    async def test_registry_without_time_values_both_restore_paths(self):
        service = ExecutionSnapshotService()
        for include_time in (False, True):
            original = self.registry(include_time)
            state = ExecutionState(ExecutionId("time-session"), original, plan_revision=PlanRevision("1"))
            snapshot = service.capture(state)
            payload = service.encode(state, original)
            self.assertEqual(SessionFrame.model_validate_json(payload).values, ())
            for change in (None, "node", "continuation"):
                registry = self.registry(include_time, change)
                for path in ("memory", "json"):
                    with self.subTest(time=include_time, change=change, path=path):
                        operation = service.restore(snapshot, registry) if path == "memory" else service.decode(payload, registry)
                        if include_time and change == "node":
                            with self.assertRaises(ValueError):
                                await operation
                        else:
                            # Session binding guards deliberately do not compare continuation versions.
                            restored = await operation
                            self.assertEqual(service.capture(restored), snapshot)
                            restored.release()
            state.release()
