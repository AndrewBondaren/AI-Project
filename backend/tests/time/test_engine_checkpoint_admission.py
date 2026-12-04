"""Local Engine transport acceptance; no server, SQLite or process restart."""
import asyncio
import inspect
import json
import unittest
from typing import Literal, get_type_hints
from unittest.mock import patch

from tests.dag_typing.invocations.test_world_calls import (
    NodeRegistry, GraphBindings, GraphCompiler, GraphRuleState, DAGExecutor,
    NodeRunner, ContractValidator, NodeValidator, ExecutionId, PlanRevision,
)
from tests.time.test_time_logging_bindings import ProjectBindingTests
from app.application.engine.nodes.time.timeSettings.registration import register_time_settings_nodes
from app.application.engine.nodes.time.timeSettings import prepareWorldTimeSettingsChangesNode as parent
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.dataModel.engine.dag.invocations.record import InvocationGraph
from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.registryKey import RegistryKey
from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommandKind as Kind
from app.dataModel.world.settings.timeOperations.changes import CalendarSelect, CalendarUpdate
from app.dataModel.world.settings.timeOperations.batch import PrepareTimeSettingsBatch, SettingsBatchRefused
from app.dataModel.world.settings.timeOperations.results import SettingsInvalid


class CheckpointReached(Exception):
    pass


class PauseAtCallStore(MemoryExecutionStore):
    async def checkpoint(self, claim, revision, status, blob):
        saved = await super().checkpoint(claim, revision, status, blob)
        graph = InvocationGraph.model_validate_json(blob)
        if graph.records[graph.root].status == "WAITING_CALLS":
            raise CheckpointReached()
        return saved


class TimeEngineCheckpointTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.fixture = ProjectBindingTests()
        self.fixture.setUp()

    def runtime(self):
        registry, bindings = NodeRegistry(), GraphBindings()
        register_time_settings_nodes(registry)
        for registration in registry.graph_registrations():
            hints = get_type_hints(registration.node_cls)
            arguments = {}
            if "pipeline" in hints:
                pipeline = hints["pipeline"]
                arguments["pipeline"] = pipeline(**{
                    name: getattr(self.fixture, name)
                    for name in inspect.signature(pipeline).parameters
                })
            bindings.nodes[registration.node_id] = registration.node_cls(**arguments)
        compiler = GraphCompiler(registry, bindings, compile_rules=lambda _: (), evaluate_rules=lambda *_: True)
        compiler.precompile()
        plan = compiler.compile(GraphRuleState(), invocation_root=parent.PrepareWorldTimeSettingsChangesNode.id)
        executor = DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()),
                               {PythonNodeExecutor: PythonNodeExecutor()})
        return executor, plan

    async def test_refusal_cancellation_and_checkpoint_guards(self):
        missing = CommandEnvelope[Literal[Kind.CALENDAR_SELECT], CalendarSelect](
            kind=Kind.CALENDAR_SELECT,
            command=CalendarSelect(base=self.fixture.base, calendar=RegistryKey("missing")))
        update = CommandEnvelope[Literal[Kind.CALENDAR_UPDATE], CalendarUpdate](
            kind=Kind.CALENDAR_UPDATE,
            command=CalendarUpdate(base=self.fixture.base, entry=self.fixture.first))
        for cancelled in (False, True):
            for commands, target in (((missing,), parent.CALENDAR_SELECT_TARGET),
                                     ((update, missing), parent.BATCH_TARGET)):
                with self.subTest(cancelled=cancelled, count=len(commands)):
                    value = parent.PrepareWorldTimeSettingsChangesInput(
                        request=PrepareTimeSettingsBatch(commands=commands))
                    executor, plan = self.runtime()
                    store = PauseAtCallStore()
                    key, root = ExecutionId("time-checkpoint-test"), parent.PrepareWorldTimeSettingsChangesNode.id
                    with self.assertRaises(CheckpointReached):
                        await executor.run_invocation(plan, key, root, PlanRevision("1"), store,
                            owner="before", workers=1, invocation_limit=20, input=value)
                    saved = await store.load(key)
                    graph = await CheckpointCodec.restore(saved.blob, plan)
                    children = [r for r in graph.records.values() if r.caller_invocation_id == graph.root]
                    self.assertEqual(len(children), 1)
                    child = children[0]
                    self.assertEqual((child.node_id, child.contract_id, child.version, child.call_key),
                                     (target.node_id, target.contract_id, target.version, parent.CALL_KEY))
                    restored = type(value).model_validate_json(graph.records[graph.root].continuation)
                    self.assertEqual(restored, value)
                    self.assertEqual(tuple(type(c.command) for c in restored.request.commands),
                                     tuple(type(c.command) for c in commands))
                    for field in ("version", "contract_id", "execution_id"):
                        wire = json.loads(saved.blob)
                        wire["records"][graph.root][field] = "incompatible"
                        with self.assertRaises(RestoreFailure):
                            await CheckpointCodec.restore(json.dumps(wire).encode(), plan)
                    wire = json.loads(saved.blob)
                    wire["records"][graph.root]["state_contract"][1] = "incompatible"
                    with self.assertRaises(RestoreFailure):
                        await CheckpointCodec.restore(json.dumps(wire).encode(), plan)
                    fresh = MemoryExecutionStore()
                    await fresh.create(key, saved.blob)
                    executor, plan = self.runtime()
                    node_cls = plan.registrations[target.node_id].node_cls
                    original = node_cls.execute
                    calls = []

                    async def execute(node, request):
                        calls.append(request)
                        if cancelled:
                            raise asyncio.CancelledError()
                        return await original(node, request)

                    with patch.object(node_cls, "execute", execute):
                        try:
                            await executor.run_invocation(plan, key, root, PlanRevision("1"), fresh,
                                owner="after", workers=1, invocation_limit=20)
                        except asyncio.CancelledError:
                            if not cancelled:
                                raise
                    final = InvocationGraph.model_validate_json((await fresh.load(key)).blob)
                    self.assertEqual(len(calls), 1)
                    self.assertEqual(set(final.records), set(graph.records))
                    terminal = final.records[final.root]
                    self.assertEqual(terminal.status, "CANCELLED" if cancelled else "SUCCEEDED")
                    if not cancelled:
                        output = parent.PrepareWorldTimeSettingsChangesOutput.model_validate_json(terminal.terminal)
                        if len(commands) == 1:
                            self.assertIs(type(output.value), SettingsInvalid)
                        else:
                            self.assertIs(type(output.value), SettingsBatchRefused)
                            self.assertEqual(output.value.command_index, 1)
                            self.assertIs(type(output.value.reason), SettingsInvalid)
                    print(f"TRACE commands={len(commands)} cancellation={cancelled}: "
                          f"WAITING_CALLS -> bytes -> new store/executor -> restore -> {terminal.status}; "
                          "one child CALL, no retry, target/key and checkpoint guards PASS", flush=True)
