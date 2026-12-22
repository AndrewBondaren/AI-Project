"""A rejected effect or binding must leave no observable partial transition."""

import unittest
from dataclasses import replace
from unittest.mock import AsyncMock, PropertyMock, patch

from pydantic import BaseModel

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import Complete
from app.application.engine.runtime.invocations.calls.slots import InvocationSlots
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.validation.transactionStepIssue import StepCheck
from app.dataModel.engine.dag.executionPhase import ExecutionPhase
from app.dataModel.engine.dag.identity import ExecutionId, ExecutionIdentity
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot, InvocationStatus
from app.dataModel.engine.dag.records import DomainReadEvidence, OutputRecord
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.calls.test_pass import workflow
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION, compiled
from tests.dag_typing.invocations.test_world_calls import COUNT, TRANSFORM, Group, Payload, Text


class StepAdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejected_error_never_contributes_reads_even_on_retry(self):
        class Other(world.TestNodeError):
            pass

        runtime = world.runtime(entry=Group, retry_policy=lambda error, attempts: attempts == 1)
        assert isinstance(runtime, tuple)
        _, plan = runtime
        proof = ProtectedValues(EXECUTION, FORMAT)
        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
        graph = owner.graph
        root = graph.records[graph.root]
        owner.begin(root)
        owner.accept(root, await Group().start(Payload()))
        child = owner.ready()[0]
        owner.begin(child)
        before = CheckpointCodec.encode(graph)
        rejected = StepEffect(error=Other(item_id=1), domain_reads=(DomainReadEvidence(domain="ignored", revision=None),))
        with self.assertRaisesRegex(ValueError, "undeclared protected error variant"):
            owner.finish(child, child.identity(), rejected)
        self.assertEqual(CheckpointCodec.encode(graph), before)
        proof.check_graph(graph)
        valid = StepEffect(error=world.TestNodeError(item_id=1))
        owner.finish(child, child.identity(), valid)
        self.assertEqual(child.status, InvocationStatus.READY)
        owner.begin(child)
        owner.finish(child, child.identity(), valid)
        restored = CheckpointCodec.decode(CheckpointCodec.encode(graph), plan, protected=proof)
        saved = restored.records[child.invocation_id]
        self.assertEqual((saved.attempt_counter, saved.error_index, saved.domain_reads), (2, 0, ()))

    async def test_missing_group_field_keeps_independent_errors_and_indices(self):
        _, plan = compiled(Group)
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
            root = owner.graph.records[owner.graph.root]
            owner.begin(root)
            before = CheckpointCodec.encode(owner.graph)
            for field, expected in (
                ("state", [(StepCheck.STATE, "missing", None), (StepCheck.INPUT, "schema_mismatch", 1)]),
                ("requests", [(StepCheck.REQUEST, "invalid_request", None), (StepCheck.STATE, "schema_mismatch", None)]),
            ):
                group = await Group().start(Payload())
                object.__setattr__(group.requests[1], "input", Text(text="bad"))
                object.__setattr__(group, "state", world.TransformResult(Text(text="bad")))
                object.__delattr__(group, field)
                with patch.object(InvocationSlots, "write") as write, self.assertRaises(TypeError) as failure:
                    owner.accept(root, group)
                write.assert_not_called()
                issues, = failure.exception.args
                self.assertEqual([(i.check, i.code, i.request_index) for i in issues], expected)
                self.assertEqual(CheckpointCodec.encode(owner.graph), before)

    async def test_tuple_subclass_normalized_at_registration_and_dispatch(self):
        class Errors(tuple):
            def __eq__(self, other):
                raise AssertionError("custom equality")

        for target in (COUNT, TRANSFORM):
            declared = replace(target, error_types=Errors(target.error_types))
            self.assertIs(type(declared.error_types), tuple)
            self.assertTrue(declared.matches(declared))
            self.assertTrue(target.matches(declared))
            self.assertTrue(declared.matches(target))
        with patch.object(world, "TRANSFORM", replace(TRANSFORM, error_types=Errors(TRANSFORM.error_types))):
            executor, plan = compiled(Group)
        result = await executor.run_invocation(plan, EXECUTION, Group.id, REVISION, MemoryExecutionStore(),
                                               owner="test", workers=1, invocation_limit=4)
        self.assertEqual(result.status, InvocationStatus.SUCCEEDED)

    async def test_wrong_prior_output_is_rejected_before_lifecycle(self):
        lifecycle = AsyncMock()
        executor, plan = compiled(Group, lifecycle=lifecycle)
        store = MemoryExecutionStore()
        args = plan, EXECUTION, Group.id, REVISION, store
        root = await executor.run_invocation(*args, owner="test", workers=1, invocation_limit=4)
        before = await store.load(EXECUTION)
        own = OutputRecord[BaseModel](identity=root.identity(), contract_id=root.contract_id,
                                      contract_version=root.version, output=Text(text="joined"))
        with self.assertRaises(RestoreFailure):
            await executor.run_invocation(*args, owner="test", workers=1, invocation_limit=4, prior_outputs=(own,))
        lifecycle.validate_restored.assert_not_called()
        self.assertEqual(await store.load(EXECUTION), before)
        await executor.run_invocation(*args, owner="test", workers=1, invocation_limit=4)
        lifecycle.validate_restored.assert_awaited_once_with(own.output)

    async def test_last_foreign_binding_rejects_entire_batch_before_restore(self):
        store = MemoryExecutionStore()
        _, compiler, executor = workflow(store, world.Left(), world.Right(), world.Source(
            deps=(world.Left.id, world.Right.id), phase=ExecutionPhase.POST_LLM,
        ))
        plan = compiler.compile(world.GraphRuleState(), invocation_root=world.Source.id)
        lifecycle = AsyncMock()
        registrations = dict(plan.registrations)
        left = registrations[world.Left.id]
        registrations[world.Left.id] = replace(left, contract=replace(left.contract, lifecycle=lifecycle))
        plan = replace(plan, registrations=registrations)
        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, world.Source.id, 3, None)

        def result(record: InvocationRecord, execution=EXECUTION) -> OutputRecord[BaseModel]:
            identity = ExecutionIdentity(execution_id=execution, node_id=record.node_id,
                                         invocation_id=record.invocation_id, plan_revision=REVISION, attempt=1)
            return OutputRecord[BaseModel](identity=identity, contract_id=record.contract_id,
                                           contract_version=record.version, output=Payload())

        first, second = owner.ready()
        owner.bind_published((result(first),))
        blob = CheckpointCodec.encode(owner.graph)
        await store.create(EXECUTION, blob)
        before = await store.load(EXECUTION)
        bad = result(second), result(first, ExecutionId("foreign"))
        with self.assertRaises(RestoreFailure):
            owner.bind_published(bad)
        self.assertEqual(CheckpointCodec.encode(owner.graph), blob)
        args = plan, EXECUTION, world.Source.id, REVISION, store
        with self.assertRaises(RestoreFailure):
            await executor.run_invocation(*args, owner="test", workers=1, invocation_limit=3, prior_outputs=bad)
        lifecycle.validate_restored.assert_not_called()
        self.assertEqual(await store.load(EXECUTION), before)
        malformed = result(second).model_copy(update={"domain_reads": ("wrong",)})
        batch = result(first), malformed
        with self.assertRaises(RestoreFailure):
            owner.bind_published(batch)
        self.assertEqual(CheckpointCodec.encode(owner.graph), blob)
        with self.assertRaises(RestoreFailure):
            await executor.run_invocation(*args, owner="test", workers=1, invocation_limit=3, prior_outputs=batch)
        lifecycle.validate_restored.assert_not_called()
        self.assertEqual(await store.load(EXECUTION), before)
        lifecycle.validate_restored.side_effect = ValueError("restore rejected")
        with self.assertRaises(RestoreFailure):
            await executor.run_invocation(*args, owner="test", workers=1, invocation_limit=3,
                                         prior_outputs=(result(second), result(first)))
        self.assertEqual(await store.load(EXECUTION), before)
        lifecycle.validate_restored.reset_mock(side_effect=True)
        root = await executor.run_invocation(*args, owner="test", workers=1, invocation_limit=3,
                                             prior_outputs=(result(second), result(first)))
        lifecycle.validate_restored.assert_awaited_once_with(Payload())
        self.assertEqual(root.status, InvocationStatus.SUCCEEDED)

    def test_prior_values_are_observed_once_and_the_batch_is_atomic(self):
        class Changing(OutputRecord[BaseModel]):
            pass

        _, compiler, _ = workflow(MemoryExecutionStore(), world.Left(), world.Right(), world.Source(
            deps=(world.Left.id, world.Right.id), phase=ExecutionPhase.POST_LLM,
        ))
        plan = compiler.compile(world.GraphRuleState(), invocation_root=world.Source.id)
        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, world.Source.id, 3, None, identity_required=True)
        records = owner.ready()
        values = (Payload(), Payload())
        batch = tuple(Changing(
            identity=ExecutionIdentity(execution_id=EXECUTION, invocation_id=r.invocation_id, node_id=r.node_id,
                                       plan_revision=REVISION, attempt=1),
            contract_id=r.contract_id, contract_version=r.version, output=value,
        ) for r, value in zip(records, values, strict=True))
        before = CheckpointCodec.encode(owner.graph)
        with patch.object(Changing, "output", PropertyMock(side_effect=(values[0], ValueError("last"))), create=True):
            with self.assertRaises(RestoreFailure):
                owner.bind_published(batch)
        self.assertEqual(CheckpointCodec.encode(owner.graph), before)
        self.assertFalse(owner._live)
        observed = PropertyMock(side_effect=(*values, Text(text="changed")))
        with patch.object(Changing, "output", observed, create=True):
            owner.bind_published(batch)
        self.assertEqual(observed.call_count, len(batch))
        restored = CheckpointCodec.decode(CheckpointCodec.encode(owner.graph), plan)
        for record, value in zip(records, values, strict=True):
            self.assertIs(owner.payload(record, InvocationSlot.TERMINAL, Payload), value)
            self.assertEqual(Payload.model_validate_json(restored.records[record.invocation_id].terminal_payload()), value)

    def test_complete_is_observed_once_and_bad_output_never_published(self):
        class Changing(Complete[Text]):
            pass

        _, plan = compiled(Group)
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), True, protected=proof)
            graph = owner.graph
            root = graph.records[graph.root]
            owner.begin(root)
            before = CheckpointCodec.encode(graph)
            with self.assertRaises((ValueError, TypeError)):
                owner.accept(root, Complete(Payload()))
            self.assertEqual(CheckpointCodec.encode(graph), before)
            first = Text(text="first")
            step = Changing(first)
            output = PropertyMock(side_effect=(first, Text(text="other")))
            with patch.object(Changing, "output", output, create=True):
                owner.accept(root, step)
                output.assert_called_once()
            self.assertIs(owner.payload(root, InvocationSlot.TERMINAL, Text), first)
            saved = CheckpointCodec.decode(CheckpointCodec.encode(graph), plan, protected=proof)
            self.assertEqual(Text.model_validate_json(saved.records[graph.root].terminal_payload()), first)
