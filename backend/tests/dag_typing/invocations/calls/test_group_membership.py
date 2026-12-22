"""Recover only admitted CALLs, including the window after join and before resume."""

import json
import unittest

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.nodeStep import CallGroup, Complete
from app.application.engine.contracts.invocation.resumeEvent import CallRuntimeFailure
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.dataModel.engine.dag.errors.callBindingIssue import CallBindingCode as Code
from app.dataModel.engine.dag.identity import CallKey, ContractId, NodeId, PlanRevision, pass_plan_instance
from app.dataModel.engine.dag.invocations.record import InvocationStatus as Status
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION, compiled


class MembershipTests(unittest.IsolatedAsyncioTestCase):
    async def group(self, protected, count=3):
        _, plan = compiled(world.Group)
        evidence = ProtectedValues(EXECUTION, FORMAT) if protected else None
        owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, world.Group.id, 12, world.Payload(),
                                             identity_required=False, protected=evidence)
        root = owner.graph.records[owner.graph.root]
        owner.begin(root)
        call = await world.Group().start(world.Payload())
        step = CallGroup(call.requests[:count], call.state)
        owner.accept(root, step)
        before = CheckpointCodec.encode(owner.graph)
        owner.accept(root, step)
        self.assertEqual(CheckpointCodec.encode(owner.graph), before)
        first, second, *pending = owner.ready()
        for child, effect in ((first, StepEffect(error=world.TestNodeError(item_id=1))),
                              (second, StepEffect(cancelled=True))):
            owner.begin(child)
            owner.finish(child, child.identity(), effect)
        return owner, root, (first, second, *pending)

    def restore(self, owner):
        graph = CheckpointCodec.decode(CheckpointCodec.encode(owner.graph), owner.plan, protected=owner.protected)
        return InvocationCoordinator(owner.plan, graph, 12, protected=owner.protected)

    def refused(self, owner, *codes):
        before = CheckpointCodec.encode(owner.graph)
        for action in (lambda: self.restore(owner), owner.ready):
            with self.assertRaises(RestoreFailure) as failure:
                action()
            self.assertEqual(tuple(issue.code for issue in failure.exception.issues), codes)
            self.assertEqual(CheckpointCodec.encode(owner.graph), before)
        return failure.exception.issues

    async def test_missing_last_is_distinguishable_from_a_short_group(self):
        for protected in (False, True):
            short, _, _ = await self.group(protected, 2)
            owner, root, (_, _, missing) = await self.group(protected)
            del owner.graph.records[missing.invocation_id]
            self.assertFalse(owner.graph.join_complete(root))
            self.assertNotEqual(CheckpointCodec.encode(short.graph), CheckpointCodec.encode(owner.graph))
            issue, = self.refused(owner, Code.MISSING)
            self.assertEqual(issue.expected_step, root.accepted_call.address)
            self.assertEqual(issue.expected.invocation_id, missing.invocation_id)
            self.assertIsNone(issue.actual)
            resumed = self.restore(short)
            self.assertEqual(resumed.ready(), (resumed.graph.records[resumed.graph.root],))

    async def test_exchange_preserves_key_set_but_changes_return_address(self):
        for protected in (False, True):
            owner, root, (first, second, last) = await self.group(protected)
            owner.begin(last)
            owner.finish(last, last.identity(), StepEffect())
            owner.ready()
            owner.begin(root)
            self.assertIsInstance(owner.event(root).get(CallKey("ok"), world.TRANSFORM), CallRuntimeFailure)
            first.call_key, second.call_key = second.call_key, first.call_key
            self.assertFalse(owner.graph.group_complete(root, 0))
            one, two = self.refused(owner, Code.CHANGED, Code.CHANGED)
            self.assertEqual((one.expected.key, one.actual.key), ("failed", "cancelled"))
            self.assertEqual((two.expected.key, two.actual.key), ("cancelled", "failed"))
            with self.assertRaises(RestoreFailure):
                owner.event(root)

    async def test_group_issues_aggregate_in_dispatch_order(self):
        for protected in (False, True):
            owner, _, (first, second, third) = await self.group(protected)
            del owner.graph.records[first.invocation_id]
            second.node_id = NodeId("other")
            third.contract_id = ContractId("other")
            issues = self.refused(owner, Code.MISSING, Code.CHANGED, Code.CHANGED)
            self.assertEqual([issue.expected.key for issue in issues], ["failed", "cancelled", "ok"])
            self.assertEqual(issues[-1].actual.contract_id, "other")

    async def test_detached_member_and_unrelated_runnable_are_refused(self):
        for protected in (False, True):
            owner, _, (_, _, third) = await self.group(protected)
            short, _, _ = await self.group(protected, 2)
            short.graph.records[third.invocation_id] = third
            self.refused(short, Code.EXTRA)
            third.caller_invocation_id = third.caller_step = third.call_key = None
            for invalid in (owner, short):
                issue, = self.refused(invalid, Code.DETACHED)
                self.assertEqual(issue.detached, third.invocation_id)
                with self.assertRaises(RestoreFailure):
                    invalid.begin(third)

    async def test_stale_membership_cannot_authorize_orphan_in_completed_branch(self):
        owner, root, (_, _, orphan) = await self.group(False)
        orphan.caller_invocation_id = orphan.caller_step = orphan.call_key = None
        root.status = Status.CANCELLED
        issue, = self.refused(owner, Code.DETACHED)
        self.assertEqual(issue.detached, orphan.invocation_id)

    async def test_duplicate_and_detached_extra_record_with_missing_key(self):
        for protected in (False, True):
            owner, root, (_, _, orphan) = await self.group(protected)
            group = root.accepted_call
            root.accepted_call = group.model_copy(update={"members": (*group.members, group.members[0])})
            self.refused(owner, Code.DUPLICATE)
            short, _, _ = await self.group(protected, 2)
            orphan.call_key = None
            short.graph.records[orphan.invocation_id] = orphan
            issue, = self.refused(short, Code.DETACHED)
            self.assertEqual(issue.detached, orphan.invocation_id)

    async def test_original_membership_required_until_event_consumed(self):
        for protected in (False, True):
            owner, root, (_, _, last) = await self.group(protected)
            owner.begin(last)
            result = StepEffect(step=Complete(world.TransformResult(world.Count(value=2))))
            owner.finish(last, last.identity(), result)
            owner.finish(last, last.identity(), result)
            for status in (Status.WAITING_CALLS, Status.READY, Status.RUNNING):
                if status == Status.READY:
                    self.assertEqual(owner.ready(), (root,))
                    self.assertEqual(owner.ready(), (root,))
                    self.assertEqual(root.step_index, 1)
                if status == Status.RUNNING:
                    owner.begin(root)
                self.assertEqual(root.status, status)
                self.restore(owner)
                saved = json.loads(CheckpointCodec.encode(owner.graph))
                del saved["records"][root.invocation_id]["accepted_call"]
                with self.assertRaises(RestoreFailure) as failure:
                    CheckpointCodec.decode(json.dumps(saved).encode(), owner.plan, protected=owner.protected)
                self.assertEqual(failure.exception.issues[0].code, Code.MISSING)
            outcome = await world.Group().resume(world.Payload(), owner.event(root))
            owner.accept(root, outcome)
            self.assertIsNone(root.accepted_call)
            self.assertEqual(self.restore(owner).ready(), ())
            legacy = json.loads(CheckpointCodec.encode(owner.graph))
            for record in legacy["records"].values():
                record.pop("accepted_call")
            restored = CheckpointCodec.decode(json.dumps(legacy).encode(), owner.plan)
            self.assertEqual(restored.records[restored.root].status, Status.SUCCEEDED)
            owner.next_pass(world.Group.id, PlanRevision("2"), set(), pass_plan_instance(1))
            current, = owner.ready()
            self.assertNotEqual(current.invocation_id, root.invocation_id)
            self.assertIsNone(current.accepted_call)
            self.restore(owner)
