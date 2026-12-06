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

    def runtime(self, root=parent.PrepareWorldTimeSettingsChangesNode.id):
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
        plan = compiler.compile(GraphRuleState(), invocation_root=root)
        executor = DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()),
                               {PythonNodeExecutor: PythonNodeExecutor()})
        return executor, plan

    async def test_all_single_routes_and_mixed_outcomes_after_restore(self):
        from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommand
        from app.dataModel.world.settings.timeOperations.changes import HoursChange, CalendarCreate, CalendarRemove, EpochCreate, EpochUpdate, EpochRemove
        from app.dataModel.world.calendar.epochs.epoch import WorldCalendarEpoch
        from app.dataModel.engine.nodes.timeSettingsContracts import TimeSettingsNodeError
        from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
        from typing import get_args

        base, entry = self.fixture.base, self.fixture.first
        key = entry.definition.system_calendar
        epoch = WorldCalendarEpoch(system_epoch=RegistryKey("reign"), display_epoch="Reign",
            description="", calendar=key, start_seconds=0, start_nanoseconds=1, start_year_label=10)
        payloads = (HoursChange(base=base, hours_per_day=30, anchors=()),
            CalendarCreate(base=base, entry=entry), CalendarUpdate(base=base, entry=entry),
            CalendarSelect(base=base, calendar=key), CalendarRemove(base=base, calendar=key, replacement=key),
            EpochCreate(base=base, epoch=epoch), EpochUpdate(base=base, epoch=epoch),
            EpochRemove(base=base, epoch=epoch.system_epoch))
        # Use the owning alias itself, without a second runtime mapping.
        branches = get_args(get_args(TimeSettingsCommand.__value__)[0])
        commands = tuple(branch(kind=get_args(branch.model_fields["kind"].annotation)[0], command=payload)
                         for branch, payload in zip(branches, payloads, strict=True))
        for group, target in (*(((c,), t) for c, t in zip(commands, parent.SETTINGS_CALLS[:8], strict=True)),
                              ((commands[2], commands[3]), parent.BATCH_TARGET)):
            for mode in ("natural", "cancel", "runtime", "error"):
                if mode == "error" and not target.error_types:
                    continue  # Batch has no declared error contract; refusals are output values.
                with self.subTest(target=target.node_id, mode=mode):
                    value = parent.PrepareWorldTimeSettingsChangesInput(request=PrepareTimeSettingsBatch(commands=group))
                    executor, plan = self.runtime()
                    key_id = ExecutionId("time-outcomes")
                    store = PauseAtCallStore()
                    with self.assertRaises(CheckpointReached):
                        await executor.run_invocation(plan, key_id, parent.PrepareWorldTimeSettingsChangesNode.id,
                            PlanRevision("1"), store, owner="before", workers=1, invocation_limit=20, input=value)
                    saved = await store.load(key_id)
                    graph = await CheckpointCodec.restore(saved.blob, plan)
                    child = next(r for r in graph.records.values() if r.caller_invocation_id == graph.root)
                    self.assertEqual((child.node_id, child.contract_id, child.version, child.call_key),
                                     (target.node_id, target.contract_id, target.version, parent.CALL_KEY))
                    self.assertEqual(type(value).model_validate_json(graph.records[graph.root].continuation), value)
                    fresh = MemoryExecutionStore()
                    await fresh.create(key_id, saved.blob)
                    executor, plan = self.runtime()
                    cls = plan.registrations[target.node_id].node_cls
                    original, calls, outputs = cls.execute, [], []
                    async def execute(node, request):
                        calls.append(request)
                        if mode == "cancel":
                            raise asyncio.CancelledError()
                        if mode == "runtime":
                            raise RuntimeError("injected child failure")
                        if mode == "error":
                            raise PythonNodeError(TimeSettingsNodeError())
                        result = await original(node, request)
                        outputs.append(result)
                        return result
                    with patch.object(cls, "execute", execute):
                        try:
                            await executor.run_invocation(plan, key_id, parent.PrepareWorldTimeSettingsChangesNode.id,
                                PlanRevision("1"), fresh, owner="after", workers=1, invocation_limit=20)
                        except asyncio.CancelledError:
                            self.assertEqual(mode, "cancel")
                    final = await CheckpointCodec.restore((await fresh.load(key_id)).blob, plan)
                    self.assertEqual(len(calls), 1)
                    self.assertEqual(calls[0].request, group[0].command if len(group) == 1 else value.request)
                    self.assertEqual(set(final.records), set(graph.records))
                    terminal = final.records[final.root]
                    self.assertEqual(terminal.status, {"natural": "SUCCEEDED", "cancel": "CANCELLED",
                                                      "runtime": "FAILED", "error": "FAILED"}[mode])
                    if outputs:
                        self.assertEqual(parent.PrepareWorldTimeSettingsChangesOutput.model_validate_json(terminal.terminal).value,
                                         outputs[0].value)
                    if mode == "error":
                        self.assertEqual(TimeSettingsNodeError.model_validate_json(terminal.terminal), TimeSettingsNodeError())

    async def test_invocation_registry_without_time_records(self):
        from dataclasses import replace
        from unittest.mock import AsyncMock
        from tests.dag_typing.invocations.test_world_calls import runtime, Pipeline
        from app.dataModel.engine.dag.identity import ContractVersion

        executor, plain = runtime()
        store = MemoryExecutionStore()
        key = ExecutionId("registry-evidence")
        await executor.run_invocation(plain, key, Pipeline.id, PlanRevision("1"), store,
            owner="first", workers=1, invocation_limit=20)
        graph = await CheckpointCodec.restore((await store.load(key)).blob, plain)
        _, time_plan = self.runtime()
        for include_time in (False, True):
            registrations = dict(plain.registrations)
            if include_time:
                registrations.update(time_plan.registrations)
            plan = replace(plain, registrations=registrations)
            graph.registry = CheckpointCodec.registry(plan)
            blob = CheckpointCodec.encode(graph)
            self.assertTrue(all(r.node_id not in time_plan.registrations for r in graph.records.values()))
            for change in (None, "node", "continuation"):
                callbacks = AsyncMock()
                modified = dict(registrations)
                for node, registration in tuple(modified.items()):
                    contract = replace(registration.contract, lifecycle=callbacks)
                    if include_time and node == parent.PrepareWorldTimeSettingsChangesNode.id:
                        if change == "node":
                            contract = replace(contract, version=ContractVersion("future"))
                        elif change == "continuation":
                            contract = replace(contract, continuation=replace(contract.continuation, version=ContractVersion("future")))
                    modified[node] = replace(registration, contract=contract)
                with self.subTest(time=include_time, change=change):
                    if include_time and change is not None:
                        with self.assertRaises(RestoreFailure) as caught:
                            await CheckpointCodec.restore(blob, replace(plan, registrations=modified))
                        self.assertEqual(str(caught.exception.__cause__), "registered contracts changed")
                        callbacks.validate_restored.assert_not_awaited()
                    else:
                        restored = await CheckpointCodec.restore(blob, replace(plan, registrations=modified))
                        self.assertEqual(restored, graph)
                        self.assertGreater(callbacks.validate_restored.await_count, 0)

    async def test_mismatch_both_workflows_terminal_restore(self):
        from app.dataModel.world.settings.timeOperations.changes import SettingsPreparationBase
        from app.dataModel.world.settings.timeOperations.batch import SettingsBatchInputMismatch
        from app.application.engine.nodes.time.timeSettings import prepareTimeSettingsBatchNode as leaf

        base = self.fixture.base
        other = SettingsPreparationBase(operation_id="other", budget=base.budget,
                                        clock=base.clock, capture=base.capture)
        def command(value):
            return CommandEnvelope[Literal[Kind.CALENDAR_UPDATE], CalendarUpdate](
                kind=Kind.CALENDAR_UPDATE, command=CalendarUpdate(base=value, entry=self.fixture.first))
        request = PrepareTimeSettingsBatch(commands=(command(base), command(other), command(base), command(other)))
        for root, input_type, output_type in (
            (parent.PrepareWorldTimeSettingsChangesNode.id, parent.PrepareWorldTimeSettingsChangesInput,
             parent.PrepareWorldTimeSettingsChangesOutput),
            (leaf.PrepareTimeSettingsBatchNode.id, leaf.PrepareTimeSettingsBatchInput, leaf.PrepareTimeSettingsBatchOutput),
        ):
            with self.subTest(root=root):
                executor, plan = self.runtime(root)
                store = MemoryExecutionStore()
                key = ExecutionId("time-mismatch")
                await executor.run_invocation(plan, key, root, PlanRevision("1"), store,
                    owner="first", workers=1, invocation_limit=20, input=input_type(request=request))
                saved = await store.load(key)
                graph = await CheckpointCodec.restore(saved.blob, plan)
                terminal = graph.records[graph.root]
                self.assertEqual(terminal.status, "SUCCEEDED")
                output = output_type.model_validate_json(terminal.terminal)
                self.assertIs(type(output.value), SettingsBatchInputMismatch)
                self.assertEqual(output.value.indices, (1, 3))
                self.assertEqual(output.value.request, request)
                self.assertTrue(all(type(c.command) is CalendarUpdate for c in output.value.request.commands))
                fresh = MemoryExecutionStore()
                await fresh.create(key, saved.blob)
                executor, plan = self.runtime(root)
                await executor.run_invocation(plan, key, root, PlanRevision("1"), fresh,
                    owner="restored", workers=1, invocation_limit=20)
                restored = await CheckpointCodec.restore((await fresh.load(key)).blob, plan)
                self.assertEqual(restored.records[restored.root].terminal, terminal.terminal)
                self.assertEqual(set(restored.records), set(graph.records))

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
