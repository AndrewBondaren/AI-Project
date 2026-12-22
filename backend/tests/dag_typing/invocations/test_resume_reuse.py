"""RT-01: domain evidence must survive the graph-to-catalog publication boundary."""

import unittest
from collections import Counter
from dataclasses import dataclass, field
from typing import Never
from unittest.mock import patch

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.contracts.executionBindings import PassStage, ResolveResult
from app.application.engine.contracts.invocation.executionOptions import InvocationOptions
from app.application.engine.contracts.invocation.executionStore import Claim, ExecutionStore
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.contracts.outputRef import OutputRef, RequiredOutput
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.invocations.sessionFrame import SessionFrame
from app.application.engine.taskType import TaskType
from app.dataModel.engine.dag.identity import ContractId, ContractVersion, DomainRevision, ExecutionId, NodeId
from app.dataModel.engine.dag.invocations.record import ExecutionCheckpointStatus, InvocationGraph, InvocationStatus
from app.dataModel.engine.dag.records import DomainReadEvidence
from tests.dag_typing.fixtures import FakeExecutor, GraphBindings, GraphRuleState
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.lifecycle_stores import execution_stores
from tests.dag_typing.invocations.test_input_wait import OPTIONS
from tests.dag_typing.invocations.test_world_calls import Text
from tests.dag_typing.llm import test_group as groups


KEY = ExecutionId("resume-reuse")
V1, V2 = DomainRevision("v1"), DomainRevision("v2")
EXECUTABLE = (PassStage.PRE_LLM, PassStage.LLM, PassStage.POST_LLM)
BEFORE_WRITE = {
    PassStage.PRE_LLM: PassStage.PRE_LLM,
    PassStage.LLM: PassStage.PRE_LLM,
    PassStage.POST_LLM: PassStage.LLM,
    PassStage.TRANSITION: PassStage.POST_LLM,
    PassStage.EFFECTS: PassStage.TRANSITION,
    PassStage.RESPONSE: PassStage.EFFECTS,
}


@dataclass
class Probe:
    version: DomainRevision
    revision: DomainRevision | None
    prepared: Counter[NodeId] = field(default_factory=Counter)
    executed: Counter[NodeId] = field(default_factory=Counter)
    effects: list[Text] = field(default_factory=list)


@dataclass(frozen=True, kw_only=True)
class Echo(PythonNode[Text, Text, Never]):
    probe: Probe

    async def execute(self, input: Text) -> Text:
        self.probe.executed[self.id] += 1
        return input


class Versioned(Echo):
    id = NodeId("versioned")

    async def prepare_input(self, view: DAGReadView) -> Text:
        self.probe.prepared[self.id] += 1
        view.record_domain_read("probe", self.probe.revision)
        return Text(text=self.probe.version)


class Independent(Echo):
    id = NodeId("independent")

    async def prepare_input(self, view: DAGReadView) -> Text:
        self.probe.prepared[self.id] += 1
        return Text(text="stable")


class Consumer(Echo):
    id = NodeId("consumer")
    sources = (Versioned.id, Independent.id)
    reads = tuple(RequiredOutput(OutputRef(node, Text)) for node in sources)

    async def prepare_input(self, view: DAGReadView) -> Text:
        self.probe.prepared[self.id] += 1
        return Text(text="+".join(view.require(ref).text for ref in self.reads))


def engine(store: ExecutionStore, probe: Probe):
    class Hooks(world.PipelineHooks):
        reads = (RequiredOutput(OutputRef(Consumer.id, Text)),)

        async def apply_effects(self, view: DAGReadView) -> None:
            probe.effects.append(view.require(self.reads[0]))

    registry, bindings = world.NodeRegistry(), GraphBindings()
    for cls in (Versioned, Independent, Consumer):
        reads = Consumer.reads if cls is Consumer else ()
        contract = NodeContract[Text, Text, Never](
            Text, Text, ContractId(cls.id), ContractVersion("1"), reads, error_types=(),
        )
        registry.register_python(cls, FakeExecutor, contract)
        bindings.nodes[cls.id] = cls(id=cls.id, probe=probe, deps=Consumer.sources if cls is Consumer else ())
    compiler = world.GraphCompiler(registry, bindings, compile_rules=lambda _: (), evaluate_rules=lambda *_: True)
    compiler.precompile()
    plan = compiler.compile(GraphRuleState(), invocation_root=Consumer.id)
    executor = world.DAGExecutor(world.NodeRunner(world.ContractValidator(), world.NodeValidator()),
                                 {FakeExecutor: FakeExecutor()}, invocation_options=InvocationOptions(store, 2, 3))
    llm = groups.GroupTests()
    llm.setUp()
    return world.DAGEngine(executor, llm.aggregate, registry, Hooks(plan), groups.Request([]),
                           world.ExecutionSnapshotService(), world.SnapshotStore(), emit=lambda _: None)


def session(graph: InvocationGraph) -> SessionFrame:
    assert graph.session is not None
    return SessionFrame.model_validate_json(graph.session)


class ResumeReuseTests(unittest.IsolatedAsyncioTestCase):
    async def _interrupt(self, store: ExecutionStore, probe: Probe, stage: PassStage, written: bool) -> None:
        write = store.checkpoint

        async def interrupt(claim: Claim, revision: int, status: ExecutionCheckpointStatus, blob: bytes) -> int:
            if status == InvocationStatus.SUCCEEDED:
                cursor = session(InvocationGraph.model_validate_json(blob)).cursor
                if cursor is not None and cursor.stage == stage:
                    if written:
                        await write(claim, revision, status, blob)
                    raise world.Crash
            return await write(claim, revision, status, blob)

        with patch.object(store, "checkpoint", interrupt), self.assertRaises(world.Crash):
            await engine(store, probe).run(KEY, TaskType.INTENT_DETECTION, max_passes=1, options=OPTIONS)

    def _check_state(self, graph: InvocationGraph, version: DomainRevision, revision: DomainRevision | None,
                     counts: Counter[NodeId], published: bool, running: bool = False) -> None:
        records = {r.node_id: r for r in graph.records.values()}
        self.assertEqual({node: r.attempt_counter for node, r in records.items()}, dict(counts))
        for node, record in records.items():
            unfinished = running and node == Consumer.id
            self.assertEqual(record.status, InvocationStatus.RUNNING if unfinished else InvocationStatus.SUCCEEDED)
        self.assertEqual(records[Versioned.id].domain_reads, (DomainReadEvidence(domain="probe", revision=revision),))
        self.assertEqual(Text.model_validate_json(records[Versioned.id].terminal_payload()), Text(text=version))
        self.assertEqual(Text.model_validate_json(records[Independent.id].terminal_payload()), Text(text="stable"))
        if running:
            self.assertIsNone(records[Consumer.id].terminal)
        else:
            self.assertCountEqual([read.result for read in records[Consumer.id].reads],
                                  [records[node].identity() for node in Consumer.sources])
            output = Text.model_validate_json(records[Consumer.id].terminal_payload())
            self.assertEqual(output, Text(text=f"{version}+stable"))
        values = session(graph).values
        self.assertCountEqual([v.identity for v in values], [r.identity() for r in records.values()] if published else [])
        for value in values:
            record = records[value.identity.node_id]
            self.assertEqual((value.reads, value.domain_reads), (record.reads, record.domain_reads))
            self.assertEqual(Text.model_validate_json(value.data), Text.model_validate_json(record.terminal_payload()))

    async def _resume(self, store: ExecutionStore, peer: ExecutionStore, stage: PassStage, written: bool,
                      recorded: DomainRevision | None, confirmed: DomainRevision | None) -> None:
        probe = Probe(V1, recorded)
        await self._interrupt(store, probe, stage, written)
        before = (await peer.load(KEY)).checked_graph()
        saved_stage = stage if written else BEFORE_WRITE[stage]
        cursor = session(before).cursor
        assert cursor is not None
        self.assertEqual(cursor.stage, saved_stage)
        running = not written and stage == PassStage.PRE_LLM
        initial = Counter((Versioned.id, Independent.id, Consumer.id))
        self._check_state(before, V1, recorded, initial, saved_stage != PassStage.PRE_LLM, running)
        self.assertEqual(probe.prepared, initial)
        self.assertEqual(probe.executed, initial)
        self.assertEqual(probe.effects, [Text(text="v1+stable")] if stage == PassStage.RESPONSE else [])

        changed = recorded is None or confirmed != recorded
        if changed:
            probe.version = probe.revision = V2
        result = await engine(peer, probe).resume(
            KEY, max_passes=1, options=OPTIONS,
            confirmed_domain_revisions={"probe": confirmed} if confirmed is not None else None,
        )
        recompute = changed and saved_stage in EXECUTABLE
        version = V2 if recompute else V1
        expected = Text(text=f"{version}+stable")
        # A completed callback can be replayed until its RESPONSE cursor is durable.
        if stage == PassStage.RESPONSE and not written:
            self.assertIn(probe.effects, ([expected], [expected, expected]))
            self.assertEqual(result, ResolveResult(True, expected))
        else:
            self.assertEqual((probe.effects, result), ([expected], ResolveResult(True, expected)))
        counts = Counter({Versioned.id: 2 if recompute else 1, Independent.id: 1,
                          Consumer.id: 2 if running or recompute else 1})
        self.assertEqual(probe.prepared, counts)
        self.assertEqual(probe.executed, counts)
        after = (await store.load(KEY)).checked_graph()
        self._check_state(after, version, V2 if recompute else recorded, counts, True)
        self.assertIsNotNone(after.response)

    async def test_confirmed_revision_reuses_all_results(self):
        await self._matrix(V1, V1)

    async def test_changed_revision_recomputes_only_before_transition(self):
        await self._matrix(V1, V2)

    async def test_missing_confirmation_recomputes_only_before_transition(self):
        await self._matrix(V1, None)

    async def test_read_without_revision_recomputes_only_before_transition(self):
        await self._matrix(None, V2)

    async def _matrix(self, recorded: DomainRevision | None, confirmed: DomainRevision | None) -> None:
        for sqlite in (False, True):
            for stage in PassStage:
                for written in (False, True):
                    with self.subTest(sqlite=sqlite, stage=stage.name, written=written):
                        with execution_stores(sqlite) as (store, peer, _):
                            await self._resume(store, peer, stage, written, recorded, confirmed)
