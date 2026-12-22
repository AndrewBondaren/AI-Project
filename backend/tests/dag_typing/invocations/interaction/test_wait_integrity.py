"""Verify wait admission, authorization and delivery through the invocation codec."""

import unittest
from typing import ClassVar
from unittest.mock import patch

from pydantic import field_serializer

from app.application.engine.contracts.invocation.executionStore import RestoreFailure
from app.application.engine.contracts.invocation.inputWait import (
    InputConflict, InputWaitContract, ResumeInput, WaitInput, WaitSpec,
)
from app.application.engine.contracts.invocation.nodeStep import Complete
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.dataModel.engine.dag.identity import WaitId
from app.dataModel.engine.dag.invocations.record import InvocationSlot, InvocationStatus
from app.dataModel.engine.dag.records import DomainReadEvidence
from tests.dag_typing.invocations import test_world_calls as world
from tests.dag_typing.invocations.test_input_wait import Ask, CHOICE, Session
from tests.dag_typing.invocations.test_protected_values import EXECUTION, FORMAT, REVISION


class Number(world.Count):
    lossy: ClassVar[bool] = False

    @field_serializer("value")
    def serialize(self, value: int) -> int:
        return value + 1 if self.lossy else value


CONTRACT = InputWaitContract(CHOICE.contract_id, CHOICE.version, Number, Number)
WAIT = WaitId("pick")


def attempt(protected: ProtectedValues | None = None):
    runtime = world.runtime(counter=Ask, counter_wait=CONTRACT)
    assert isinstance(runtime, tuple)
    _, plan = runtime
    owner = InvocationCoordinator.create(plan, EXECUTION, REVISION, Ask.id, 3, None, protected=protected)
    session = Session("allowed")
    owner.interaction = session
    owner.graph.interaction_owner = session.owner
    record = owner.graph.records[owner.graph.root]
    owner.begin(record)
    return owner, record, session


def wait_step():
    return WaitInput(WaitSpec(WAIT, CONTRACT, "question", Number(value=2), 3), world.Payload())


class WaitIntegrityTests(unittest.TestCase):
    def tearDown(self):
        Number.lossy = False

    def test_rejected_wait_has_no_effect_on_the_running_attempt(self):
        for protected in (None, ProtectedValues(EXECUTION, FORMAT)):
            owner, record, _ = attempt(protected)
            if protected is None:
                owner.interaction = Session("different")
            before = CheckpointCodec.encode(owner.graph)
            effect = StepEffect(step=wait_step(), prepared=world.Payload(),
                                domain_reads=(DomainReadEvidence(domain="ignored", revision=None),))
            with self.assertRaises(PermissionError if protected is None else RestoreFailure):
                owner.finish(record, record.identity(), effect)
            self.assertEqual(CheckpointCodec.encode(owner.graph), before)
            self.assertFalse(owner._live)
            if protected is not None:
                protected.check_graph(owner.graph)
            owner.accept(record, Complete(world.Count(value=7)))
            recovered = CheckpointCodec.decode(CheckpointCodec.encode(owner.graph), owner.plan, protected=protected)
            saved = recovered.records[recovered.root]
            self.assertEqual((saved.status, saved.domain_reads, saved.input), (InvocationStatus.SUCCEEDED, (), None))

    def test_lossy_intermediate_and_input_are_rejected_before_publication(self):
        owner, record, session = attempt()
        graph, plan = owner.graph, owner.plan
        before = CheckpointCodec.encode(graph)
        Number.lossy = True
        with self.assertRaises(ValueError):
            owner.accept(record, wait_step())
        self.assertEqual(CheckpointCodec.encode(graph), before)
        Number.lossy = False
        owner.accept(record, wait_step())
        waiting = CheckpointCodec.encode(graph)
        reopened = CheckpointCodec.decode(waiting, plan)
        for source in (graph, reopened):
            item, = InputWaitCoordinator.waiting(source, plan).pending
            self.assertEqual((item.wait_id, item.expected_revision, item.intermediate), (WAIT, 3, Number(value=2)))
        request = ResumeInput[Number](wait_id=WAIT, request_id="reply", expected_revision=3, payload=Number(value=1))
        Number.lossy = True
        with patch.object(session, "authorize") as authorize, self.assertRaises(ValueError):
            InputWaitCoordinator.accept(graph, plan, request, session)
        authorize.assert_not_called()
        self.assertEqual(CheckpointCodec.encode(graph), waiting)
        Number.lossy = False
        with self.assertRaises(PermissionError):
            InputWaitCoordinator.accept(graph, plan, request, Session("different"))
        with self.assertRaises(InputConflict):
            InputWaitCoordinator.accept(graph, plan, request.model_copy(update={"expected_revision": 2}), session)
        self.assertEqual(CheckpointCodec.encode(graph), waiting)
        with patch.object(session, "authorize", wraps=session.authorize) as authorize:
            receipt, changed = InputWaitCoordinator.accept(graph, plan, request, session)
            self.assertTrue(changed)
            restored = CheckpointCodec.decode(CheckpointCodec.encode(graph), plan)
            self.assertEqual(InputWaitCoordinator.accept(restored, plan, request, session), (receipt, False))
            authorize.assert_called_once()
            self.assertIs(authorize.call_args.args[1], request.payload)
        self.assertFalse(InputWaitCoordinator.waiting(restored, plan).pending)
        result = InputWaitCoordinator.event(restored, plan, restored.records[restored.root])
        assert result is not None
        self.assertEqual(result.get(CONTRACT), request.payload)
        self.assertIsNone(InvocationSlot.TERMINAL.field.select(record))

    def test_authorization_cannot_change_the_accepted_value(self):
        owner, record, session = attempt()
        owner.accept(record, wait_step())
        before = CheckpointCodec.encode(owner.graph)
        request = ResumeInput[Number](wait_id=WAIT, request_id="reply", expected_revision=3, payload=Number(value=1))

        def mutate(binding, payload):
            object.__setattr__(payload, "value", 9)

        with patch.object(session, "authorize", mutate), self.assertRaises(InputConflict):
            InputWaitCoordinator.accept(owner.graph, owner.plan, request, session)
        self.assertEqual(CheckpointCodec.encode(owner.graph), before)
