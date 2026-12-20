"""Structural admission only. No physical transaction or domain dependency."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from types import MethodType
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.continuationContract import ContinuationContract
from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import (
    Call, CallGroup, Commit, Complete, Rollback, SuspendedCall,
)
from app.application.engine.contracts.invocation.resumeEvent import CallResults
from app.application.engine.contracts.invocation.transactionGroup import TransactionGroup
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.nodeTypes.compiledNode import CompiledNode
from app.application.engine.nodeTypes.publicNode import PublicAccess, PublicNode, PublicUsage
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.nodeTypes.support.nodeKind import NodeKind
from app.application.engine.nodeTypes.transactionalPythonNode import TransactionalPythonNode
from app.application.engine.registration.nodeRegistration import PublicNodeRegistration
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.dag.context.dagReadView import PublishedDAGReadView
from app.application.engine.runtime.dag.dagExecutor import DAGExecutor
from app.application.engine.runtime.dag.executionState import ExecutionState
from app.application.engine.runtime.dag.lifecycle.executionSnapshotService import ExecutionSnapshotService
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.graphs.graphCompiler import GraphCompiler
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.application.engine.runtime.validation.transactionStepIssue import StepCheck
from app.application.engine.validation.nodeValidationError import NodeErrorSeverity, NodeValidationError
from app.application.engine.validation.validationStatus import ValidationResult, ValidationStatus
from app.dataModel.engine.dag.errors.transactionGraphIssue import TransactionGraphCode as Code
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractVersion, DomainId, ExecutionId, NodeId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationRecord
from app.dataModel.engine.dag.nodeStatus import NodeStatus
from tests.dag_typing.fixtures import GraphBindings, GraphRuleState, LeafOutput, NodeInput, TestNodeError, identity
from tests.dag_typing.invocations.test_world_calls import CountCaller, Payload, Pipeline, runtime


FIRST = CallTarget(NodeId("first"), ContractId("first"), ContractVersion("1"), NodeInput, LeafOutput, (TestNodeError,))
SECOND = replace(FIRST, node_id=NodeId("second"), contract_id=ContractId("second"))
TX = replace(FIRST, node_id=NodeId("tx"), contract_id=ContractId("tx"))
STATE = ContinuationContract(ContractId("state"), ContractVersion("1"), NodeInput)
REV = PlanRevision("1")
KEY = ExecutionId("isolated")


def contract(target, **kwargs):
    return NodeContract(target.input_type, target.output_type, target.contract_id, target.version, (),
                        error_types=target.error_types, **kwargs)


class Service:
    async def read(self, request: NodeInput) -> int:
        return request.value

    async def other(self, request: NodeInput) -> int:
        raise AssertionError("wrong service entry")


class Ordinary(PythonNode[NodeInput, LeafOutput, TestNodeError]):
    id = NodeId("ordinary")

    async def prepare_input(self, view):
        return NodeInput(value=1)

    async def execute(self, input):
        return LeafOutput(value=input.value)


@dataclass(frozen=True, kw_only=True)
class First(PublicNode[NodeInput, LeafOutput, TestNodeError]):
    id: NodeId = FIRST.node_id
    domain = DomainId("owner")
    access = PublicAccess.READ
    usage = PublicUsage.TRANSACTION
    public_method: Callable[[NodeInput], Awaitable[int]] = field(repr=False)

    async def prepare_input(self, view):
        raise AssertionError("unexpected preparation")

    async def execute(self, input):
        return LeafOutput(value=await self.public_method(input))


@dataclass(frozen=True, kw_only=True)
class Second(First):
    id: NodeId = SECOND.node_id
    domain = DomainId("peer")


class Tx(TransactionalPythonNode[NodeInput, LeafOutput, TestNodeError, NodeInput]):
    id = TX.node_id
    owner = TransactionGroup(First.domain, (FIRST,))
    participants = (TransactionGroup(Second.domain, (SECOND,)),)

    async def prepare_input(self, view):
        raise AssertionError("unexpected transaction input")

    async def start(self, input):
        raise AssertionError("unexpected transaction start")

    async def resume(self, state, event):
        raise AssertionError("unexpected transaction resume")


class Caller(ResumablePythonNode[NodeInput, LeafOutput, TestNodeError, NodeInput]):
    id = NodeId("caller")
    async def prepare_input(self, view):
        return NodeInput(value=1)

    async def start(self, input):
        return Commit(LeafOutput(value=1))

    async def resume(self, state, event):
        return Rollback(LeafOutput(value=1))


class Bindings(GraphBindings):
    def __init__(self):
        super().__init__()
        self.service = Service()

    def public_service(self, node_id):
        return self.service


class TransactionFixture(IsolatedAsyncioTestCase):
    def setUp(self):
        self.registry = NodeRegistry()
        self.bindings = Bindings()
        self.compiler = GraphCompiler(self.registry, self.bindings, compile_rules=lambda _: (),
                                      evaluate_rules=lambda *_: True)
        self.runner = NodeRunner(ContractValidator(), NodeValidator())
        self.registry.register_python(Ordinary, PythonNodeExecutor, contract(replace(FIRST, contract_id="ordinary")))
        self.bindings.nodes[Ordinary.id] = Ordinary(id=Ordinary.id)

    def public(self, cls, target):
        decl = PublicNodeRegistration(cls.id, cls, NodeKind.PYTHON, contract(target), PythonNodeExecutor,
                                      method=Service.read)
        self.registry.register_python(cls, PythonNodeExecutor, decl.contract, declaration=decl)
        actual = self.registry.get(cls.id, decl.contract)
        service = self.bindings.service
        self.bindings.nodes[cls.id] = cls(public_method=decl.bind(actual, service, service.read))
        self.assertIs(actual, decl)
        return decl

    def composition(self, cls=Tx):
        final = self.registry.register_resumable(cls, PythonNodeExecutor, contract(TX, continuation=STATE))
        self.bindings.nodes[cls.id] = cls(id=cls.id)
        return self.registry.get(cls.id, final)

    def group(self, second=Second):
        self.public(First, FIRST)
        self.public(second, SECOND)
        return self.composition()

    def caller(self, calls):
        value = contract(replace(TX, contract_id="caller"), continuation=STATE, calls=calls)
        self.registry.register_resumable(Caller, PythonNodeExecutor, value)
        self.bindings.nodes[Caller.id] = Caller(id=Caller.id)
        return self.registry.get(Caller.id, value)

    def compile(self, root=Ordinary.id):
        self.compiler.precompile()
        return self.compiler.compile(GraphRuleState(), invocation_root=root)


class TransactionTests(TransactionFixture):
    def test_registration_and_dynamic_reachability(self):
        registration = self.group()
        self.assertIs(registration.contract.calls[0], FIRST)
        self.assertIs(registration.contract.calls[1], SECOND)
        self.caller((TX,))
        plan = self.compile()
        self.assertEqual(tuple(plan.nodes), (Ordinary.id,))
        for root in (Caller.id, Tx.id, First.id, None):
            with self.subTest(root=root), self.assertRaisesRegex(ValueError, "mode B"):
                self.compiler.compile(GraphRuleState(), invocation_root=root)

    def test_invalid_roles_and_declarations(self):
        class Mixed(First, ResumablePythonNode):
            pass
        with self.assertRaises(TypeError):
            self.registry.register_python(Tx, PythonNodeExecutor, contract(TX))
        with self.assertRaises(TypeError):
            self.registry.register_resumable(First, PythonNodeExecutor, contract(FIRST, continuation=STATE))
        for cls in (First, Mixed):
            with self.assertRaises(TypeError):
                self.registry.register_python(cls, PythonNodeExecutor, contract(FIRST))
        for kwargs in ({}, {"continuation": STATE, "calls": (FIRST,)},
                       {"continuation": STATE, "retry_policy": lambda *_: True}):
            with self.assertRaises(TypeError):
                self.registry.register_resumable(Tx, PythonNodeExecutor, contract(TX, **kwargs))
        for attr, value in (("owner", None), ("owner", (Tx.owner,)), ("participants", []),
                            ("participants", (Tx.owner,)), ("participants", (TransactionGroup(Second.domain, (FIRST,)),))):
            with self.subTest(attr=attr, value=value), patch.object(Tx, attr, value), self.assertRaises((TypeError, ValueError)):
                self.composition()
        with self.assertRaises(ValueError):
            TransactionGroup(DomainId(" bad"), (FIRST,))
        with self.assertRaises(TypeError):
            TransactionGroup(First.domain, [FIRST])
        self.assertEqual(self.registry.ids(), (Ordinary.id,))

    def test_public_binding_identity_and_ordinary_polymorphism(self):
        class Child(First):
            pass
        class Plain(Ordinary):
            pass
        class Hidden(First, Ordinary):
            pass
        decl = self.public(First, FIRST)
        service = self.bindings.service
        self.assertIs(decl.bind(decl, service, service.read).__self__, service)
        for reg, method in ((replace(decl), service.read), (decl, service.other), (decl, Service().read)):
            with self.assertRaises(TypeError):
                decl.bind(reg, service, method)
        self.bindings.nodes[Ordinary.id] = Plain(id=Ordinary.id)
        self.compile()
        with patch.object(First, "execute", Ordinary.execute), self.assertRaises(TypeError):
            self.compile()
        for node in (Child(public_method=service.read), First(public_method=Service().read), First(public_method=service.other)):
            self.bindings.nodes[First.id] = node
            with self.assertRaises(TypeError):
                self.compile()
        self.bindings.nodes[First.id] = First(public_method=service.read)
        self.bindings.nodes[Ordinary.id] = Hidden(id=Ordinary.id, public_method=service.read)
        with self.assertRaises(TypeError):
            self.compile()

    def test_graph_collects_independent_relations_before_plan(self):
        class Invalid(Second):
            domain = DomainId("unrelated")
            usage = PublicUsage.STANDALONE
        self.group(Invalid)
        self.caller((FIRST,))
        self.bindings.nodes[First.id] = First(public_method=self.bindings.service.read, deps=(Ordinary.id,))
        with self.assertRaises(ValueError) as caught:
            self.compiler.precompile()
        self.assertEqual([(i.code, i.caller, i.target) for i in caught.exception.args[0]], [
            (Code.DEPENDENCY, First.id, Ordinary.id), (Code.TARGET_DOMAIN, Tx.id, Second.id),
            (Code.TARGET_USAGE, Tx.id, Second.id), (Code.ORDINARY_CALL, Caller.id, First.id),
        ])
        with self.assertRaises(RuntimeError):
            self.compiler.compile(GraphRuleState())

    def test_dual_use_and_dependency_escape(self):
        class Both(Second):
            usage = PublicUsage.BOTH
        self.group(Both)
        self.assertEqual(self.compile(Both.id).root_members, {Both.id})
        self.bindings.nodes[Ordinary.id] = Ordinary(id=Ordinary.id, deps=(First.id,))
        with self.assertRaises(ValueError):
            self.compile()

    def test_registered_owner_cannot_be_reassigned_with_identical_calls(self):
        self.group()
        with patch.object(Tx, "owner", replace(Tx.owner, domain=DomainId("other"))):
            with self.assertRaisesRegex(TypeError, "groups changed"):
                self.compile()

    async def test_direct_runner_and_executor_refuse_before_method(self):
        reg = self.public(First, FIRST)
        tx = self.composition()
        leaf = self.bindings.nodes[First.id]
        request = NodeInput(value=1)
        attempt = identity(First.id)
        view = PublishedDAGReadView(First.id, (), {}, {}, attempt.execution_id)
        executor = PythonNodeExecutor()
        with self.assertRaisesRegex(TypeError, "mode B"):
            await executor.execute(leaf, request)
        outcome = await self.runner.run(leaf, view, attempt, reg, executor, explicit_input=request)
        self.assertEqual(outcome.status, NodeStatus.FAILED)
        for state, event in ((None, None), (request, CallResults(()))):
            effect = await self.runner.run_resumable(self.bindings.nodes[Tx.id], view, identity(Tx.id),
                                                     tx, request, state, event, 0, False)
            self.assertEqual(effect.diagnostics[0].message, "TypeError")

    async def test_ordinary_checkpoint_and_session_are_unchanged(self):
        plan = self.compile()
        session = ExecutionSnapshotService()
        old = session.encode(ExecutionState(KEY, self.registry, plan_revision=REV), self.registry)
        original = InvocationCoordinator.create(plan, KEY, REV, Ordinary.id, 8, None).graph
        blob = CheckpointCodec.encode(original)
        self.group()
        fresh = self.compile()
        self.assertEqual(fresh.pre_llm_levels, plan.pre_llm_levels)
        self.assertEqual(self.compile(None).pre_llm_levels, plan.pre_llm_levels)
        self.assertEqual(await CheckpointCodec.restore(blob, fresh), original)
        self.assertEqual(session.encode(await session.decode(old, self.registry), self.registry), old)

    async def test_direct_transaction_entry_and_restore_without_caller(self):
        self.group()
        self.caller((TX,))
        plan = self.compile()
        executor, _ = runtime()
        store = MemoryExecutionStore()
        for root in (First.id, Tx.id, Caller.id):
            with self.assertRaises(ValueError):
                await executor.run_invocation(plan, KEY, root, REV, store, owner="test", workers=1, invocation_limit=8)
        with self.assertRaises(KeyError):
            await store.load(KEY)
        graph = InvocationCoordinator.create(plan, KEY, REV, Ordinary.id, 8, None).graph
        blob = CheckpointCodec.encode(graph)
        await store.create(KEY, blob)
        with self.assertRaises(ValueError):
            await executor.run_invocation(plan, KEY, First.id, REV, store, owner="test", workers=1, invocation_limit=8)
        self.assertEqual((await store.load(KEY)).blob, blob)
        node = self.bindings.nodes[First.id]
        registration = next(reg for reg in self.registry.graph_registrations() if reg.node_id == First.id)
        forged = replace(plan, nodes={**plan.nodes, First.id: CompiledNode(node, ())},
                         registrations={**plan.registrations, First.id: registration})
        graph.registry = CheckpointCodec.registry(forged)
        child = InvocationRecord(execution_id=KEY, invocation_id="root/first", node_id=First.id,
                                 plan_instance_id="root", contract_id=FIRST.contract_id, version=FIRST.version,
                                 plan_revision=REV)
        graph.records[child.invocation_id] = child
        with self.assertRaisesRegex(RestoreFailure, "invalid invocation checkpoint") as caught:
            await CheckpointCodec.restore(CheckpointCodec.encode(graph), forged)
        self.assertIn("incompatible invocation role", str(caught.exception.__cause__))

    async def test_direct_ordinary_root_remains_supported_on_replay(self):
        executor, plan = runtime()
        self.assertEqual(plan.invocation_root, Pipeline.id)
        store = MemoryExecutionStore()
        for _ in range(2):
            result = await executor.run_invocation(plan, KEY, CountCaller.id, REV, store, owner="test",
                                                   workers=1, invocation_limit=8, input=Payload())
            self.assertEqual(result.node_id, CountCaller.id)
            self.assertEqual(result.terminal_payload(), '{"value":5}')

    def test_exact_step_and_provisional_output(self):
        class FakeCommit(Commit):
            pass
        reg = self.group()
        state, output = NodeInput(value=1), LeafOutput(value=1)
        key = CallKey("first")
        call = Call(key, FIRST, state, state)
        for good in (call, Commit(output), Rollback(output)):
            self.runner.validate_transaction_step(reg, good, identity(Tx.id), 0)
        for bad in (Complete(output), FakeCommit(output), Commit(state), SuspendedCall(key, FIRST, state, state),
                    replace(call, state=output), replace(call, target=replace(FIRST)), CallGroup((call,), state)):
            with self.subTest(step=bad), self.assertRaises(TypeError):
                self.runner.validate_transaction_step(reg, bad, identity(Tx.id), 0)

    async def test_ordinary_runner_and_coordinator_never_publish_commands(self):
        reg = self.caller(())
        plan = self.compile(Caller.id)
        coordinator = InvocationCoordinator.create(plan, KEY, REV, Caller.id, 8, None)
        record = coordinator.graph.records[coordinator.graph.root]
        coordinator.begin(record)
        node = self.bindings.nodes[Caller.id]
        for state, event in ((None, None), (NodeInput(value=1), CallResults(()))):
            effect = await self.runner.run_resumable(node, coordinator.view(record), record.identity(),
                                                     reg, None, state, event, 0, False)
            self.assertIsNone(effect.step)
            self.assertEqual(effect.diagnostics[0].message, "TypeError")
        output = LeafOutput(value=1)
        coordinator.accept(record, Complete(output))
        for command in (Commit(output), Rollback(output)):
            with self.assertRaises(TypeError):
                coordinator.accept(record, command)
            with self.assertRaises(TypeError):
                coordinator.finish(record, record.identity(), StepEffect(step=command))


class TransactionAdmissionTests(TransactionFixture):
    def test_factory_cannot_mix_ordinary_python_roles(self):
        class Mixed(Caller, Ordinary):
            async def execute(self, input):
                return LeafOutput(value=99)

        class SameRole(Caller):
            pass

        self.caller(())
        self.bindings.nodes[Caller.id] = SameRole(id=Caller.id)
        self.compile(Caller.id)
        for key in (Caller.id, Ordinary.id):
            with self.subTest(key=key), patch.dict(self.bindings.nodes, {key: Mixed(id=key)}):
                with self.assertRaisesRegex(TypeError, "mixed Python node roles"):
                    self.compiler.precompile()
                with self.assertRaises(RuntimeError):
                    self.compiler.compile(GraphRuleState(), invocation_root=key)

    def test_factory_cannot_split_method_identity_across_property_reads(self):
        self.public(First, FIRST)
        methods = iter((Service().read, Service().read, self.bindings.service.other))
        with patch.object(First, "public_method", property(lambda _: next(methods))):
            with self.assertRaisesRegex(TypeError, "request-local node"):
                self.compiler.precompile()

    def test_method_identity_cannot_be_spoofed_via_dunder_class(self):
        class Fake:
            __class__ = MethodType

            def __init__(self, receiver, function):
                self.__self__ = receiver
                self.__func__ = function

            async def __call__(self, request):
                return 999

        decl = self.public(Second, SECOND)
        service = self.bindings.service
        fake = Fake(service, Service.read)
        self.assertIsInstance(fake, MethodType)
        with self.assertRaisesRegex(TypeError, "unexpected public service or method"):
            decl.bind(decl, service, fake)
        with patch.dict(self.bindings.nodes, {Second.id: Second(public_method=fake)}):
            with self.assertRaisesRegex(TypeError, "bound public method"):
                self.compiler.precompile()
        node = self.bindings.nodes[Second.id]
        with patch.object(Second, "execute", Fake(node, Second.execute)):
            with self.assertRaisesRegex(TypeError, "public adapter changed"):
                self.compiler.precompile()

    def test_empty_method_slot_cannot_use_getattr(self):
        class Fallback(Second):
            usage = PublicUsage.BOTH

            def __init__(self, *, public_method):
                PythonNode.__init__(self, id=self.id)

            def __getattr__(self, name):
                if name == "public_method":
                    return service.read
                raise AttributeError(name)

        service = self.bindings.service
        self.public(Fallback, SECOND)
        with self.assertRaisesRegex(TypeError, "public method"):
            self.compiler.precompile()

    async def test_shared_instance_cannot_rebind_an_existing_plan(self):
        class Shared(Second):
            usage = PublicUsage.BOTH
            cached = None

            def __new__(cls, **kwargs):
                if cls.cached is None:
                    cls.cached = super().__new__(cls)
                return cls.cached

        calls = []

        async def read(service, request):
            calls.append(service)
            return request.value

        with patch.object(Service, "read", read):
            first = self.bindings.service
            decl = self.public(Shared, SECOND)
            plan = self.compile(Shared.id)
            second = self.bindings.service = Service()
            with self.assertRaisesRegex(TypeError, "already bound"):
                Shared(public_method=decl.bind(decl, second, second.read), priority=777)
            self.assertEqual(plan.nodes[Shared.id].node.priority, 50)
            executor = DAGExecutor(self.runner, {PythonNodeExecutor: PythonNodeExecutor()})
            result = await executor.run_invocation(plan, KEY, Shared.id, REV, MemoryExecutionStore(),
                                                   owner="test", workers=1, invocation_limit=8, input=NodeInput(value=7))
            self.assertEqual(result.terminal_payload(), '{"value":7}')
            self.assertEqual(calls, [first])

    async def test_compiled_binding_rejects_replaced_receiver_before_create_or_claim(self):
        class Dual(Second):
            usage = PublicUsage.BOTH

        self.public(Dual, SECOND)
        plan = self.compile(Dual.id)
        executor = DAGExecutor(self.runner, {PythonNodeExecutor: PythonNodeExecutor()})
        store = MemoryExecutionStore()
        await executor.run_invocation(plan, KEY, Dual.id, REV, store, owner="test", workers=1,
                                      invocation_limit=8, input=NodeInput(value=7))
        object.__setattr__(plan.nodes[Dual.id].node, "_public_method", Service().read)
        with patch.object(store, "create") as create, patch.object(store, "claim") as claim:
            for key in (ExecutionId("fresh"), KEY):
                with self.subTest(key=key), self.assertRaisesRegex(TypeError, "compiled public method changed"):
                    await executor.run_invocation(plan, key, Dual.id, REV, store, owner="test", workers=1,
                                                  invocation_limit=8, input=NodeInput(value=7))
            create.assert_not_called()
            claim.assert_not_called()

    async def test_adapter_is_rechecked_after_async_preparation(self):
        started, resume = asyncio.Event(), asyncio.Event()
        calls = []

        class Dual(Second):
            usage = PublicUsage.BOTH

            async def prepare_input(self, view):
                started.set()
                await resume.wait()
                return NodeInput(value=1)

        async def read(service, request):
            calls.append(service)
            return request.value

        with patch.object(Service, "read", read):
            decl = self.public(Dual, SECOND)
            node = self.compile(Dual.id).nodes[Dual.id].node
            attempt = identity(Dual.id)
            view = PublishedDAGReadView(Dual.id, (), {}, {}, attempt.execution_id)
            async def during_preparation():
                started.clear()
                resume.clear()
                task = asyncio.create_task(self.runner.run(node, view, attempt, decl, PythonNodeExecutor()))
                await asyncio.wait_for(started.wait(), timeout=3)
                return task

            task = await during_preparation()
            with patch.object(Dual, "public_method", property(lambda _: Service().read)):
                resume.set()
                self.assertEqual((await task).status, NodeStatus.FAILED)
            task = await during_preparation()
            object.__setattr__(node, "_public_method", Service().read)
            resume.set()
            self.assertEqual((await task).status, NodeStatus.FAILED)
            self.assertEqual(calls, [])

    async def test_dual_method_is_pinned_to_the_compiled_request(self):
        class Dual(Second):
            usage = PublicUsage.BOTH

        first, second = self.bindings.service, Service()
        calls = []

        async def read(service, request):
            calls.append(service)
            return 1 if service is first else 2

        with patch.object(Service, "read", read):
            decl = self.public(Dual, SECOND)
            original = self.compile(Dual.id)
            self.bindings.service = second
            self.bindings.nodes[Dual.id] = Dual(public_method=decl.bind(decl, second, second.read))
            rebuilt = self.compile(Dual.id)
            executor = DAGExecutor(self.runner, {PythonNodeExecutor: PythonNodeExecutor()})
            store = MemoryExecutionStore()
            results = await asyncio.gather(*(
                executor.run_invocation(
                    plan, ExecutionId(f"request-{index}"), Dual.id, REV, store,
                    owner="test", workers=1, invocation_limit=8, input=NodeInput(value=7),
                )
                for index, plan in enumerate((original, rebuilt), 1)
            ))
            self.assertEqual([LeafOutput.model_validate_json(r.terminal_payload()).value for r in results], [1, 2])
            with patch.object(Dual, "public_method", property(lambda _: second.read)):
                with self.assertRaisesRegex(TypeError, "request-local node"):
                    await executor.run_invocation(original, KEY, Dual.id, REV, store, owner="test",
                                                  workers=1, invocation_limit=8, input=NodeInput(value=7))
                with self.assertRaises(KeyError):
                    await store.load(KEY)
            self.assertCountEqual(calls, [first, second])

    def test_independent_state_and_input_diagnostics(self):
        reg = self.group()
        state = NodeInput.model_construct(value="bad state")
        request = NodeInput.model_construct(value="bad input")
        call = Call(CallKey("first"), FIRST, request, state)
        with patch.object(self.runner._semantic, "validate") as semantic:
            for bad_state, field in ((state, "value"), (LeafOutput(value=1), None)):
                with self.subTest(state=bad_state), self.assertRaises(TypeError) as caught:
                    self.runner.validate_transaction_step(reg, replace(call, state=bad_state), identity(Tx.id), 0)
                self.assertEqual([(i.check, i.code, i.field) for i in caught.exception.args[0]], [
                    (StepCheck.STATE, "schema_mismatch", field),
                    (StepCheck.INPUT, "schema_mismatch", "value"),
                ])
            semantic.assert_not_called()

    def test_command_structural_and_semantic_diagnostics(self):
        reg = self.group()
        report = ValidationResult(ValidationStatus.USER_ERROR, [
            NodeValidationError("invalid_total", "total exceeded", NodeErrorSeverity.USER_ERROR, "value"),
            NodeValidationError("conflict", "conflicting output", NodeErrorSeverity.FAIL),
        ])
        for command in (Commit, Rollback):
            with self.subTest(command=command), patch.object(self.runner._semantic, "validate", return_value=report) as semantic:
                with self.assertRaises(TypeError) as structural:
                    self.runner.validate_transaction_step(reg, command(LeafOutput.model_construct(value="bad")),
                                                          identity(Tx.id), 0)
                issue, = structural.exception.args[0]
                self.assertEqual((issue.check, issue.code, issue.field), (StepCheck.OUTPUT, "schema_mismatch", "value"))
                semantic.assert_not_called()
                with self.assertRaises(ValueError) as failure:
                    self.runner.validate_transaction_step(reg, command(LeafOutput(value=1)), identity(Tx.id), 0)
                semantic.assert_called_once()
                self.assertEqual([(i.check, i.status, i.code, i.message, i.severity, i.field)
                                  for i in failure.exception.args[0]], [
                    (StepCheck.SEMANTIC, report.status, e.code, e.message, e.severity, e.field) for e in report.errors
                ])

    def test_each_forbidden_dual_dependency_is_reported_once(self):
        class Dual(Second):
            usage = PublicUsage.BOTH

        self.group(Dual)
        self.bindings.nodes[Dual.id] = replace(self.bindings.nodes[Dual.id], deps=(First.id, Ordinary.id))
        with self.assertRaises(ValueError) as caught:
            self.compiler.precompile()
        self.assertEqual([(i.code, i.caller, i.target) for i in caught.exception.args[0]], [
            (Code.DEPENDENCY, Dual.id, First.id), (Code.DEPENDENCY, Dual.id, Ordinary.id),
        ])
