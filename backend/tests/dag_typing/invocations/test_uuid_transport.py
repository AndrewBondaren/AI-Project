"""Engine transport probe only; no production Pack binding or pin lifecycle."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from typing import Never
import unittest
from unittest.mock import patch
from uuid import UUID

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.continuationContract import ContinuationContract
from app.application.engine.contracts.invocation.executionStore import Claim, ExecutionStore
from app.application.engine.contracts.invocation.nodeStep import Call, Complete, NodeStep
from app.application.engine.contracts.invocation.resumeEvent import CallResults, CallSuccess, ResumeEvent
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.dag.dagExecutor import DAGExecutor
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.graphs.graphCompiler import GraphCompiler
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractVersion, ExecutionId, PlanRevision
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.engine.dag.invocations.record import ExecutionCheckpointStatus, InvocationGraph
from app.dataModel.worldPack.read.pinnedManifest import ManifestPinRead
from app.db.repositories.sqlite.dagExecutions.executionStore import SQLiteExecutionStore
from tests.dag_typing.fixtures import GraphBindings, GraphRuleState


TARGET = CallTarget[ManifestPinRead, ManifestPinRead, Never](
    NodeId("uuid-echo"), ContractId("uuid-echo"), ContractVersion("1"), ManifestPinRead, ManifestPinRead, ())
KEY = CallKey("pin")


@dataclass(frozen=True, kw_only=True)
class EchoPin(PythonNode[ManifestPinRead, ManifestPinRead, Never]):
    id: NodeId = TARGET.node_id

    async def prepare_input(self, view: DAGReadView) -> ManifestPinRead:
        raise AssertionError("explicit CALL input required")

    async def execute(self, input: ManifestPinRead) -> ManifestPinRead:
        return input


@dataclass(frozen=True, kw_only=True)
class PinCaller(ResumablePythonNode[ManifestPinRead, ManifestPinRead, Never, ManifestPinRead]):
    id: NodeId = NodeId("uuid-caller")

    async def prepare_input(self, view: DAGReadView) -> ManifestPinRead:
        raise AssertionError("explicit root input required")

    async def start(self, input: ManifestPinRead) -> NodeStep[ManifestPinRead, ManifestPinRead]:
        return Call(KEY, TARGET, input, input)

    async def resume(self, state: ManifestPinRead, event: ResumeEvent) -> NodeStep[ManifestPinRead, ManifestPinRead]:
        assert isinstance(event, CallResults)
        result = event.get(KEY, TARGET)
        assert isinstance(result, CallSuccess)
        assert result.output == state
        return Complete(result.output)


def runtime():
    registry, bindings = NodeRegistry(), GraphBindings()
    registry.register_python(EchoPin, PythonNodeExecutor, NodeContract(
        ManifestPinRead, ManifestPinRead, TARGET.contract_id, TARGET.version, (), error_types=()))
    registry.register_resumable(PinCaller, PythonNodeExecutor, NodeContract(
        ManifestPinRead, ManifestPinRead, ContractId("uuid-caller"), ContractVersion("1"), (),
        calls=(TARGET,), error_types=(), continuation=ContinuationContract(
            ContractId("uuid-state"), ContractVersion("1"), ManifestPinRead)))
    bindings.nodes[EchoPin.id] = EchoPin()
    bindings.nodes[PinCaller.id] = PinCaller()
    compiler = GraphCompiler(registry, bindings, compile_rules=lambda rules: (), evaluate_rules=lambda *_: True)
    compiler.precompile()
    return (DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()),
                        {PythonNodeExecutor: PythonNodeExecutor()}),
            compiler.compile(GraphRuleState(), invocation_root=PinCaller.id))


class CheckpointReached(Exception):
    pass


class UUIDTransportTests(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, store: ExecutionStore, path: Path | None = None) -> None:
        executor, plan = runtime()
        execution, revision = ExecutionId("uuid-transport"), PlanRevision("1")
        coordinator = InvocationCoordinator.create(plan, execution, revision, PinCaller.id, 8, None)
        identity = await store.get_store_id()
        pin = ManifestPinRead(store_id=identity, execution_id=execution, invocation_id=coordinator.graph.root,
                              logical_read_key="manifest", pin_id="pin-original", world_uid="world-original", max_bytes=1234)
        wire = InvocationCoordinator.encode(pin, ManifestPinRead)
        self.assertEqual(ManifestPinRead.model_validate_json(wire), pin)
        coordinator.graph.records[coordinator.graph.root].input = wire
        await store.create(execution, CheckpointCodec.encode(coordinator.graph))
        checkpoint = store.checkpoint

        async def pause(claim: Claim, revision: int, status: ExecutionCheckpointStatus, blob: bytes) -> int:
            saved = await checkpoint(claim, revision, status, blob)
            graph = InvocationGraph.model_validate_json(blob)
            if graph.records[graph.root].status == "WAITING_CALLS":
                raise CheckpointReached()
            return saved

        with patch.object(store, "checkpoint", pause), self.assertRaises(CheckpointReached):
            await executor.run_invocation(plan, execution, PinCaller.id, revision, store,
                                          owner="before", workers=1, invocation_limit=8, input=pin)
        saved = await store.load(execution)
        graph = await CheckpointCodec.restore(saved.blob, plan)
        child = next(r for r in graph.records.values() if r.caller_invocation_id == graph.root)
        assert child.input is not None
        continuation = graph.records[graph.root].continuation
        assert continuation is not None
        self.assertEqual(ManifestPinRead.model_validate_json(child.input), pin)
        self.assertEqual(ManifestPinRead.model_validate_json(continuation), pin)
        if path is not None:
            assert isinstance(store, SQLiteExecutionStore)
            store.db.close()
            store = SQLiteExecutionStore(self.enterContext(closing(sqlite3.connect(path))))
        self.assertEqual(await store.get_store_id(), identity)
        executor, plan = runtime()
        terminal = await executor.run_invocation(plan, execution, PinCaller.id, revision, store,
                                                owner="after", workers=1, invocation_limit=8)
        self.assertEqual(terminal.status, "SUCCEEDED")
        result = ManifestPinRead.model_validate_json(terminal.terminal_payload())
        self.assertIs(type(result.store_id), UUID)
        self.assertEqual(result, pin)
        self.assertEqual(result.invocation_id, graph.root)
        self.assertNotEqual(result.invocation_id, child.invocation_id)

    async def test_memory_call_restore(self):
        await self.exercise(MemoryExecutionStore())

    async def test_sqlite_call_reopen_restore(self):
        path = Path(self.enterContext(TemporaryDirectory())) / "dag.db"
        connection = self.enterContext(closing(sqlite3.connect(path)))
        schema = Path(__file__).resolve().parents[3] / "app/db/migrations/0001_initial.sql"
        connection.executescript(schema.read_text("utf8"))
        await self.exercise(SQLiteExecutionStore(connection), path)
