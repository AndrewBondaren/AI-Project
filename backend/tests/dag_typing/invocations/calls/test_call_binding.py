"""A CALL uses the declared signature and the values seen during admission."""

import unittest
from dataclasses import replace
from enum import StrEnum
from unittest.mock import AsyncMock, PropertyMock, patch

from app.application.engine.contracts.invocation.nodeStep import Call, CallGroup, CallRequest
from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.resumeEvent import CallResults, CallSuccess, ReturnedCall
from app.dataModel.engine.dag.identity import PlanRevision
from app.application.engine.runtime.invocations.calls.slots import InvocationSlots
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.validation.transactionStepIssue import StepCheck
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractVersion, NodeId
from app.dataModel.engine.dag.invocations.record import InvocationSlot, InvocationStatus
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION, compiled
from tests.dag_typing.invocations.test_world_calls import (
    COUNT, Group, Payload, Pipeline, PipelineState, Text, TransformResult,
)


class CallBindingTests(unittest.IsolatedAsyncioTestCase):
    def test_result_lookup_never_uses_caller_equality(self):
        class Key(str):
            def __eq__(self, other):
                raise AssertionError("untrusted equality")

        ok = ReturnedCall(CallKey(Key("ok")), COUNT, CallSuccess(world.Count(value=1)))
        other = ReturnedCall(CallKey("other"), COUNT, CallSuccess(world.Count(value=2)))
        for entries in ((ok, other), (other, ok)):
            event = CallResults(entries)
            for entry in entries:
                self.assertIs(event.get(CallKey(Key(entry.key)), COUNT), entry.result)
            with self.assertRaises(KeyError):
                event.get(CallKey(Key("missing")), COUNT)
            with self.assertRaises(TypeError):
                event.get(CallKey("ok"), world.TRANSFORM)

    async def test_route_precedes_lifecycle(self):
        lifecycle = AsyncMock()
        executor, plan = compiled(Group, lifecycle=lifecycle)
        store = MemoryExecutionStore()

        async def run(revision, *, identity_required=False):
            await executor.run_invocation(plan, EXECUTION, Group.id, revision, store,
                                          owner="test", workers=1, invocation_limit=4, identity_required=identity_required)

        await run(REVISION)
        before = await store.load(EXECUTION)
        with self.assertRaises(RestoreFailure):
            await run(PlanRevision("other"))
        with self.assertRaises(RestoreFailure):
            await run(REVISION, identity_required=True)
        lifecycle.validate_restored.assert_not_called()
        self.assertEqual(await store.load(EXECUTION), before)
        await run(REVISION)
        lifecycle.validate_restored.assert_awaited_once_with(Text(text="joined"))

    async def test_view_admits_all_local_bindings_before_reading_any_payload(self):
        runtime = world.runtime(entry=Group, diamond=True)
        assert isinstance(runtime, tuple)
        _, plan = runtime
        for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 16, Payload(),
                                                 identity_required=True, protected=proof)
            graph = owner.graph
            root = graph.records[graph.root]
            owner.begin(root)
            owner.accept(root, await Group().start(Payload()))
            values = {}
            for record in graph.records.values():
                if record.node_id in (world.Source.id, world.Left.id, world.Right.id):
                    owner.begin(record)
                    values[record.invocation_id] = Payload()
                    owner.accept(record, world.Complete(values[record.invocation_id]))
            first, other, _ = (r for r in graph.records.values() if r.node_id == world.Merge.id)
            original = first.dependency_bindings
            with patch.object(owner, "payload") as read:
                with self.assertRaises(RestoreFailure):
                    owner.view(first.model_copy())
                first.dependency_bindings = (original[0], other.dependency_bindings[1])
                with self.assertRaises(RestoreFailure):
                    owner.view(first)
                first.dependency_bindings = original
                read.assert_not_called()
            for consumer in (first, other):
                view = owner.view(consumer)
                left = consumer.dependency_bindings[0]
                self.assertIs(view.require(world.RequiredOutput(world.OutputRef(world.Left.id, Payload))), values[left])
                result = view.dependency_reads[0].result
                assert result is not None
                self.assertEqual(result.invocation_id, left)

    async def test_scheduler_never_starts_a_second_pipeline_after_target_admission(self):
        class ChangingCall(Call[Payload, world.Count, world.TestNodeError, PipelineState]):
            pass

        executor, plan = compiled()
        store = MemoryExecutionStore()
        step = ChangingCall(CallKey("count"), COUNT, Payload(), PipelineState(waiting_for="count"))
        target = PropertyMock(side_effect=[COUNT, replace(COUNT, node_id=Pipeline.id)])
        with patch.object(ChangingCall, "target", target, create=True), patch.object(Pipeline, "start", return_value=step) as start:
            result = await executor.run_invocation(plan, EXECUTION, Pipeline.id, REVISION, store,
                                                   owner="single", workers=1, invocation_limit=6)
            start.assert_awaited_once()
            target.assert_called_once()
        self.assertEqual(result.status, InvocationStatus.SUCCEEDED)
        saved = await CheckpointCodec.restore((await store.load(EXECUTION)).blob, plan)
        self.assertEqual([r.invocation_id for r in saved.records.values() if r.node_id == Pipeline.id], [saved.root])

    async def test_enum_identifiers_match_equivalent_target_and_round_trip(self):
        class Identifier(StrEnum):
            COUNT = "count"
            VERSION = "1"

        target = replace(COUNT, node_id=NodeId(Identifier.COUNT), contract_id=ContractId(Identifier.COUNT),
                         version=ContractVersion(Identifier.VERSION))
        self.assertTrue(target.matches(target))
        self.assertTrue(COUNT.matches(target))
        self.assertTrue(target.matches(COUNT))
        with patch.object(world, "COUNT", target):
            executor, plan = compiled()
        store = MemoryExecutionStore()
        result = await executor.run_invocation(plan, EXECUTION, Pipeline.id, REVISION, store,
                                               owner="enum", workers=1, invocation_limit=6)
        self.assertEqual(result.status, InvocationStatus.SUCCEEDED)
        CheckpointCodec.decode((await store.load(EXECUTION)).blob, plan)

    async def test_dispatch_and_replay_use_one_observation_of_each_target(self):
        _, plan = compiled()
        other = replace(COUNT, node_id=Pipeline.id)
        for grouped in (False, True):
            for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
                with self.subTest(grouped=grouped, protected=proof is not None):
                    owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 6,
                                                         Payload(), True, protected=proof)
                    graph = owner.graph
                    root = graph.records[graph.root]
                    owner.begin(root)
                    value = Payload()
                    state = PipelineState(waiting_for="count")
                    key = CallKey("last")
                    single = Call(key, COUNT, value, state)
                    group = CallGroup((COUNT.request(CallKey("first"), Payload()), COUNT.request(key, value)), state)
                    # Supply a different declaration on a second read of the same request.
                    request = group.requests[-1] if grouped else single
                    first = group.requests[0] if grouped else None
                    reads: list[object] = []

                    def read_target(item: object):
                        if item is first:
                            return COUNT
                        reads.append(item)
                        return COUNT if len(reads) == 1 else other

                    before = None
                    for _ in range(2):
                        reads.clear()
                        with patch.object(CallRequest if grouped else Call, "target", property(read_target), create=True):
                            owner.accept(root, group if grouped else single)
                        self.assertEqual(len(reads), 1)
                        self.assertIs(reads[0], request)
                        blob = CheckpointCodec.encode(graph)
                        if before is not None:
                            self.assertEqual(blob, before)
                        before = blob
                    children = owner.ready()
                    self.assertEqual(len(children), 2 if grouped else 1)
                    self.assertTrue(all(child.node_id == COUNT.node_id for child in children))
                    last = next(child for child in children if child.call_key == key)
                    self.assertIs(owner.payload(last, InvocationSlot.INPUT, Payload), value)
                    CheckpointCodec.decode(CheckpointCodec.encode(graph), plan)
                    if proof is not None:
                        proof.check_graph(graph)

    async def test_missing_key_and_independent_failures_are_reported_together(self):
        _, plan = compiled(Group)
        for missing in (0, 1):
            for proof in (None, ProtectedValues(EXECUTION, FORMAT)):
                with self.subTest(index=missing, protected=proof is not None):
                    owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 4, Payload(), protected=proof)
                    graph = owner.graph
                    root = graph.records[graph.root]
                    owner.begin(root)
                    before = CheckpointCodec.encode(graph)
                    step = await Group().start(Payload())
                    object.__delattr__(step.requests[missing], "key")
                    object.__setattr__(step.requests[1 - missing], "input", Text(text="wrong"))
                    object.__setattr__(step, "state", TransformResult(Text(text="wrong")))
                    with patch.object(InvocationSlots, "write") as write, self.assertRaises(TypeError) as error:
                        owner.accept(root, step)
                    issues, = error.exception.args
                    self.assertEqual([(i.check, i.code, i.request_index) for i in issues], [
                        (StepCheck.REQUEST, "invalid_request", missing),
                        (StepCheck.STATE, "schema_mismatch", None),
                        (StepCheck.INPUT, "schema_mismatch", 1 - missing),
                    ])
                    write.assert_not_called()
                    self.assertEqual(CheckpointCodec.encode(graph), before)
                    if proof is not None:
                        proof.check_graph(graph)
