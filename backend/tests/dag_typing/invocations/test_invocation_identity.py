"""Invocation address compatibility across the catalog, dispatch and restore."""

import json
import unittest
from dataclasses import dataclass, replace

from pydantic import TypeAdapter

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import Complete
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.dag.context.dagContext import DAGContext
from app.application.engine.runtime.graphs.graphCompiler import GraphCompiler
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.planInstance import PlanInstance
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.dataModel.engine.dag.identity import (
    ContractId, ContractVersion, ExecutionId, NodeId, PlanInstanceId, PlanInstanceIdValue, PlanRevision,
    call_plan_instance, invocation_id, pass_plan_instance, root_plan_instance,
)
from app.dataModel.engine.dag.invocations.projection import ProjectionFormat
from tests.dag_typing.fixtures import FakeExecutor, GraphBindings, GraphRuleState
from tests.dag_typing.invocations.test_world_calls import Payload, Pipeline, Source, runtime


@dataclass(frozen=True, kw_only=True)
class Nested(Source):
    id: NodeId = NodeId("b/c")


@dataclass(frozen=True, kw_only=True)
class Short(Source):
    id: NodeId = NodeId("c")


EXECUTION = ExecutionId("invocation-identity")
REVISION = PlanRevision("1")


class InvocationIdentityTests(unittest.TestCase):
    def setUp(self):
        self.registry = NodeRegistry()
        bindings = GraphBindings()
        for node in (Short(), Nested(deps=(Short.id,))):
            contract = NodeContract(Payload, Payload, ContractId(node.id), ContractVersion("1"), (), error_types=())
            self.registry.register_python(type(node), FakeExecutor, contract)
            bindings.nodes[node.id] = node
        compiler = GraphCompiler(self.registry, bindings, compile_rules=lambda rules: (), evaluate_rules=lambda *_: True)
        compiler.precompile()
        self.plan = compiler.compile(GraphRuleState(), invocation_root=Nested.id)
        self.owner = InvocationCoordinator.create(self.plan, EXECUTION, REVISION, Nested.id, 12, Payload())

    def test_collision_rejected_without_reusing_or_creating_a_record(self):
        for _ in range(2):
            current, = self.owner.ready()
            self.owner.begin(current)
            self.owner.accept(current, Complete(Payload()))
        completed = CheckpointCodec.encode(self.owner.graph)
        instance = PlanInstanceId("a")
        first = self.owner.allocate(Nested.id, instance)
        self.assertEqual(first.invocation_id, "a/b/c")
        self.assertIs(self.owner.allocate(Nested.id, instance), first)
        before = CheckpointCodec.encode(self.owner.graph)
        with self.assertRaises(ValueError):
            self.owner.allocate(Short.id, PlanInstanceId("a/b"))
        self.assertEqual(CheckpointCodec.encode(self.owner.graph), before)
        # An allocated closure cannot run until admitted as a pass or a CALL.
        with self.assertRaises(RestoreFailure):
            CheckpointCodec.decode(before, self.plan)
        admitted = InvocationCoordinator(self.plan, CheckpointCodec.decode(completed, self.plan), 12)
        admitted.next_pass(Nested.id, REVISION, set(), instance)
        restored = CheckpointCodec.decode(CheckpointCodec.encode(admitted.graph), self.plan)
        self.assertEqual(restored.records[first.invocation_id], first)

    def test_record_reuse_checks_both_components_and_execution(self):
        graph = self.owner.graph
        root = graph.records[graph.root]
        for field, value in (("plan_instance_id", "other"), ("node_id", "c"),
                             ("invocation_id", "root/c"), ("execution_id", "other")):
            with self.subTest(field=field):
                graph.records[graph.root] = root.model_copy(update={field: value})
                with self.assertRaises(RestoreFailure):
                    self.owner.allocate(Nested.id, root_plan_instance())
                with self.assertRaises(RestoreFailure):
                    CheckpointCodec.decode(CheckpointCodec.encode(graph), self.plan)

    def test_rejects_alternate_interpretation_of_same_wire_key(self):
        saved = json.loads(CheckpointCodec.encode(self.owner.graph))
        self.assertEqual(saved["root"], "root/b/c")
        record = saved["records"][saved["root"]]
        record.update(plan_instance_id="root/b", node_id="c", contract_id="c", dependency_bindings=[])
        with self.assertRaises(RestoreFailure):
            CheckpointCodec.decode(json.dumps(saved).encode(), self.plan)

    def test_validation_applies_before_any_bindings_or_attempts(self):
        snapshot = DAGContext(EXECUTION, self.registry).capture()
        for value in ("a/b", "", " root", "root "):
            with self.subTest(value=value):
                instance = PlanInstanceId(value)
                with self.assertRaises(ValueError):
                    TypeAdapter(PlanInstanceIdValue).validate_python(instance)
                with self.assertRaises(ValueError):
                    PlanInstance.bind(instance, ())
                with self.assertRaises(ValueError):
                    replace(snapshot, plan_instance_id=instance)
        for make in (call_plan_instance, pass_plan_instance):
            for value in (-1, False):
                with self.subTest(make=make, value=value), self.assertRaises(ValueError):
                    make(value)

    def test_catalog_and_graph_share_address_across_attempts(self):
        context = DAGContext(EXECUTION, self.registry)
        for attempt in (1, 2):
            identity = context.begin_attempt(Nested.id, REVISION)
            self.assertEqual(identity.invocation_id, self.owner.graph.root)
            self.assertEqual(identity.attempt, attempt)
            context.close_attempt(identity)
        snapshot = context.capture()
        with self.assertRaises(ValueError):
            replace(snapshot, plan_instance_id=pass_plan_instance(2))
        self.assertEqual(invocation_id(pass_plan_instance(2), Nested.id), "pass-2/b/c")

    def test_invalid_next_pass_does_not_advance_revision_or_counter(self):
        proof = ProtectedValues(EXECUTION, ProjectionFormat(version=ContractVersion("test")))
        for protected in (None, proof):
            with self.subTest(protected=protected is not None):
                owner = InvocationCoordinator.create(self.plan, EXECUTION, REVISION, Nested.id, 12, None,
                                                     protected=protected)
                before = CheckpointCodec.encode(owner.graph)
                with self.assertRaises(ValueError):
                    owner.next_pass(Nested.id, PlanRevision("2"), set(), PlanInstanceId("a/b"))
                self.assertEqual(CheckpointCodec.encode(owner.graph), before)
                CheckpointCodec.decode(before, self.plan, protected=protected)


class InvocationAddressReplayTests(unittest.IsolatedAsyncioTestCase):
    async def test_call_resume_and_pass_wire_addresses(self):
        built = runtime()
        assert isinstance(built, tuple)
        executor, plan = built
        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 12, None)
        for _ in range(10):
            ready = owner.ready()
            if not ready:
                break
            record, = ready
            owner.begin(record)
            effect = await executor._invocation_step(owner, record)
            owner.finish(record, record.identity(), effect)
            graph = await CheckpointCodec.restore(CheckpointCodec.encode(owner.graph), plan)
            owner = InvocationCoordinator(plan, graph, 12)
        self.assertEqual(tuple(owner.graph.records), (
            "root/pipeline", "call-1/count", "call-2/transform", "call-3/format", "call-4/transform",
        ))
        root = owner.graph.root
        self.assertEqual(owner.graph.records[root].attempt_counter, 3)
        owner.next_pass(Pipeline.id, PlanRevision("2"), {root}, root_plan_instance())
        self.assertEqual(owner.graph.root, root)
        owner.next_pass(Pipeline.id, PlanRevision("3"), set(), pass_plan_instance(2))
        self.assertEqual(owner.graph.root, "pass-2/pipeline")
