import unittest
from dataclasses import replace
from enum import StrEnum
from typing import ClassVar
from unittest.mock import AsyncMock, patch
from uuid import UUID

from pydantic import BaseModel, ConfigDict, PrivateAttr, SerializationInfo, field_serializer, field_validator

from app.application.engine.contracts.executionBindings import ResolveResult
from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.executionStore import Checkpoint, RestoreFailure
from app.application.engine.contracts.invocation.inputWait import Failed
from app.application.engine.contracts.invocation.nodeStep import Call, Complete
from app.application.engine.contracts.invocation.resumeEvent import CallFailure
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.application.engine.runtime.invocations.protectedResponse import ProtectedFailure, ProtectedResponse
from app.application.engine.runtime.invocations.protectedValues import ProtectedValues
from app.application.engine.runtime.invocations.recovery.terminalReplay import terminal_result
from app.application.engine.runtime.invocations.stepEffect import StepEffect
from app.application.engine.runtime.invocations.valueProjection import project
from app.application.engine.runtime.validation.transactionStepIssue import StepCheck
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.identity import CallKey, ContractVersion, ExecutionId, PlanRevision
from app.dataModel.engine.dag.invocations.projection import ProjectionFormat, ProjectionKind
from app.dataModel.engine.dag.invocations.record import (
    CompletedOutcome, ExecutionResponseStatus, ExecutionStopIntent, FailedOutcome, InvocationGraph,
    InvocationRecord, InvocationSlot, InvocationStatus,
)
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.fields.fieldRef import FieldRef
from app.dataModel.fields.validatedFieldPath import FieldSegment, ModelIdentity
from app.dataModel.validation.diagnostics.fieldPathError import FieldPathError
from tests.dag_typing.invocations.test_world_calls import (
    COUNT, TRANSFORM, Count, Group, Payload, Pipeline, PipelineState, Text, TransformRequest, TransformResult, runtime,
)


EXECUTION = ExecutionId("protected")
REVISION = PlanRevision("1")
FORMAT = ProjectionFormat(version=ContractVersion("fixture"))
OTHER_FORMAT = ProjectionFormat(version=ContractVersion("incompatible"))


class Code(StrEnum):
    MISSING = "missing"
    INVALID = "invalid"


class Issue(FieldPathError[Code]):
    pass


class Refused(NodeError):
    issues: tuple[Issue, ...]


class SpecificRefusal(Refused):
    pass


class UndeclaredRefusal(SpecificRefusal):
    pass


class Reply(Payload):
    text: str
    normalize: ClassVar[bool] = False
    writes: ClassVar[int] = 0

    @field_serializer("text")
    def encode_text(self, value: str, info: SerializationInfo) -> str:
        Reply.writes += 1
        return value if info.round_trip else value.lower()

    @field_validator("text")
    @classmethod
    def read_text(cls, value: str) -> str:
        return value.upper() if cls.normalize else value


class Scalars(BaseModel):
    model_config = ConfigDict(frozen=True)
    items: tuple[None, bool, int, str, bytes, UUID, float, Code]


class Hidden(Payload):
    _secret: int = PrivateAttr(default=1)


class OtherText(Payload):
    __module__ = Text.__module__
    __qualname__ = Text.__qualname__
    text: str


class Envelope(Payload):
    nested: Text | OtherText
    change_variant: ClassVar[bool] = False

    @field_validator("nested")
    @classmethod
    def select_variant(cls, value: Text | OtherText) -> Text | OtherText:
        return OtherText(text=value.text) if cls.change_variant else value


def rejection() -> SpecificRefusal:
    request = CheckedPath.root(TransformRequest)
    operation = request.field(FieldRef[TransformRequest, str](lambda: TransformRequest, lambda r: r.operation))
    value = request.field(FieldRef[TransformRequest, str](lambda: TransformRequest, lambda r: r.value))
    return SpecificRefusal(issues=(
        Issue(code=Code.MISSING, path=operation.freeze(), message="first"),
        Issue(code=Code.INVALID, path=value.freeze(), message="second"),
    ))


def compiled(entry=Pipeline, lifecycle=None):
    built = runtime(entry=entry, entry_lifecycle=lifecycle)
    assert isinstance(built, tuple)
    return built


def dispatched():
    _, plan = compiled(Group)
    target = CallTarget[TransformRequest, TransformResult, Refused](
        TRANSFORM.node_id, TRANSFORM.contract_id, TRANSFORM.version,
        TransformRequest, TransformResult, (Refused, SpecificRefusal),
    )
    registrations = dict(plan.registrations)
    leaf = registrations[target.node_id]
    parent = registrations[Group.id]
    registrations[target.node_id] = replace(leaf, contract=replace(leaf.contract, error_types=target.error_types))
    registrations[Group.id] = replace(parent, contract=replace(parent.contract, calls=(target,)))
    plan = replace(plan, registrations=registrations)
    evidence = ProtectedValues(EXECUTION, FORMAT)
    coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Group.id, 10, Payload(), protected=evidence)
    root = coordinator.graph.records[coordinator.graph.root]
    coordinator.begin(root)
    step = Call(CallKey("child"), target, TransformRequest(operation="count", value="C"), Payload())
    coordinator.finish(root, root.identity(), StepEffect(step=step))
    child, = coordinator.ready()
    coordinator.begin(child)
    return coordinator, evidence, root, child, target


class ProtectedValueTests(unittest.IsolatedAsyncioTestCase):
    async def test_nested_calls_restore_each_step_and_reuse_across_pass(self):
        executor, plan = compiled()
        evidence = ProtectedValues(EXECUTION, FORMAT)
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, None, protected=evidence)
        for _ in range(10):
            ready = coordinator.ready()
            if not ready:
                break
            record, = ready
            coordinator.begin(record)
            effect = await executor._invocation_step(coordinator, record)
            coordinator.finish(record, record.identity(), effect)
            graph = await CheckpointCodec.restore(CheckpointCodec.encode(coordinator.graph), plan, protected=evidence)
            coordinator = InvocationCoordinator(plan, graph, 10, protected=evidence)
        root = graph.records[graph.root]
        self.assertEqual(coordinator.payload(root, InvocationSlot.TERMINAL, Text).text, "count=5")
        old = CheckpointCodec.encode(graph)
        coordinator.next_pass(Pipeline.id, PlanRevision("2"), {root.invocation_id}, root.plan_instance_id)
        restored = CheckpointCodec.decode(CheckpointCodec.encode(graph), plan, protected=evidence)
        self.assertEqual(restored.pass_number, 1)
        self.assertEqual(restored.records[graph.root].plan_revision, REVISION)
        with self.assertRaises(RestoreFailure):
            CheckpointCodec.decode(old, plan, protected=evidence)

    def test_return_exact_error_and_order_before_and_after_restore(self):
        coordinator, evidence, root, child, target = dispatched()
        error = rejection()
        coordinator.finish(child, child.identity(), StepEffect(error=error))
        self.assertEqual(child.error_index, 1)
        self.assertEqual(child.terminal, Refused(issues=error.issues).model_dump_json(round_trip=True))
        coordinator.ready()
        blob = CheckpointCodec.encode(coordinator.graph)
        graph = CheckpointCodec.decode(blob, coordinator.plan, protected=evidence)
        resumed = InvocationCoordinator(coordinator.plan, graph, 10, protected=evidence)
        for current in (coordinator, resumed):
            result = current.event(current.graph.records[root.invocation_id]).get(CallKey("child"), target)
            assert isinstance(result, CallFailure)
            self.assertIs(type(result.error), SpecificRefusal)
            self.assertEqual([(issue.code, issue.path.projection()) for issue in result.error.issues],
                             [(Code.MISSING, ("operation",)), (Code.INVALID, ("value",))])
        for index in (0, 2, None):
            with self.subTest(index=index), self.assertRaises(RestoreFailure):
                child.error_index = index
                CheckpointCodec.decode(CheckpointCodec.encode(coordinator.graph), coordinator.plan, protected=evidence)
        child.error_index = 1
        reversed_error = SpecificRefusal(issues=error.issues[::-1])
        with patch.object(SpecificRefusal, "model_validate_json", return_value=reversed_error), self.assertRaises(RestoreFailure):
            coordinator.event(root)
        self.assertEqual(CheckpointCodec.encode(coordinator.graph), blob)

    def test_undeclared_subclass_and_changed_error_registration(self):
        coordinator, evidence, _, child, target = dispatched()
        with self.assertRaisesRegex(ValueError, "undeclared protected error"):
            coordinator.finish(child, child.identity(), StepEffect(error=UndeclaredRefusal(issues=rejection().issues)))
        coordinator.finish(child, child.identity(), StepEffect(error=rejection()))
        registrations = dict(coordinator.plan.registrations)
        reg = registrations[target.node_id]
        registrations[target.node_id] = replace(reg, contract=replace(reg.contract, error_types=(SpecificRefusal, Refused)))
        changed = replace(coordinator.plan, registrations=registrations)
        with self.assertRaises(RestoreFailure):
            CheckpointCodec.decode(CheckpointCodec.encode(coordinator.graph), changed, protected=evidence)

    def test_input_continuation_and_return_addresses(self):
        coordinator, evidence, root, child, _ = dispatched()
        coordinator.finish(child, child.identity(), StepEffect(step=Complete(TransformResult(Count(value=1)))))
        blob = CheckpointCodec.encode(coordinator.graph)
        for field, replacement in (("call_key", CallKey("other")), ("input", None), ("attempt_counter", 2)):
            graph = InvocationGraph.model_validate_json(blob)
            setattr(graph.records[child.invocation_id], field, replacement)
            with self.subTest(field=field), self.assertRaises(RestoreFailure):
                CheckpointCodec.decode(CheckpointCodec.encode(graph), coordinator.plan, protected=evidence)
        root.continuation = None
        with self.assertRaises(RestoreFailure):
            coordinator.begin(child)
        with self.assertRaises(RestoreFailure):
            CheckpointCodec.decode(blob, coordinator.plan, protected=ProtectedValues(EXECUTION, FORMAT))
        evidence.format = OTHER_FORMAT
        with self.assertRaises(RestoreFailure):
            CheckpointCodec.decode(blob, coordinator.plan, protected=evidence)

    async def test_decoder_change_on_same_wire_stops_lifecycle_and_payload(self):
        lifecycle = AsyncMock()
        _, plan = compiled(lifecycle=lifecycle)
        evidence = ProtectedValues(EXECUTION, FORMAT)
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, Payload(), protected=evidence)
        root = coordinator.graph.records[coordinator.graph.root]
        coordinator.begin(root)
        coordinator.finish(root, root.identity(), StepEffect(step=Complete(Text(text="C"))))
        blob = CheckpointCodec.encode(coordinator.graph)
        with patch.object(Text, "model_validate_json", side_effect=[Text(text="C"), Text(text="c"), Text(text="c")]):
            with self.assertRaises(RestoreFailure):
                await CheckpointCodec.restore(blob, plan, protected=evidence)
            lifecycle.validate_restored.assert_not_called()
            with self.assertRaises(RestoreFailure):
                coordinator.payload(root, InvocationSlot.TERMINAL, Text)

    def test_first_round_trip_and_duplicate_return(self):
        coordinator, _, root, child, _ = dispatched()
        output = TransformResult(Text(text="C"))
        effect = StepEffect(step=Complete(output))
        with patch.object(TransformResult, "model_dump_json", return_value='{"text":"c"}'):
            with self.assertRaisesRegex(ValueError, "codec changed"):
                coordinator.finish(child, child.identity(), effect)
        self.assertIsNone(child.terminal)
        self.assertFalse(coordinator.graph.join_complete(root))
        coordinator.finish(child, child.identity(), effect)
        with patch.object(TransformResult, "model_dump_json", side_effect=AssertionError):
            coordinator.finish(child, child.identity(), effect)
        coordinator.ready()
        with patch.object(TransformResult, "model_validate_json", return_value=TransformResult(Count(value=1))):
            with self.assertRaises(RestoreFailure):
                coordinator.event(root)

    def test_projection_scalar_types_and_hidden_state(self):
        items = (None, True, 1, "1", b"1", UUID(int=1), -0.0, Code.INVALID)
        source = project(Scalars(items=items), Scalars)
        self.assertNotEqual(source, project(Scalars(items=(*items[:6], 0.0, Code.INVALID)), Scalars))
        self.assertIs(source.data[0], ProjectionKind.MODEL)
        self.assertEqual(source.data[-1], (("items", ("tuple", 8, (
            ("none",), ("bool", True), ("int", 1), ("str", "1"), ("bytes", "31"),
            ("uuid", UUID(int=1).hex), ("float", "-0x0.0p+0"),
            ("enum", Code.__module__, Code.__qualname__, ("str", "invalid")),
        ))),))
        with self.assertRaises(ValueError):
            project(Hidden(), Hidden)
        with self.assertRaises(ValueError):
            project(Scalars.model_construct(items=[]), Scalars)

    def test_response_envelope_uses_actual_non_round_trip_codec(self):
        Reply.writes = 0
        with self.assertRaisesRegex(ValueError, "response codec changed"):
            ProtectedResponse.encode(EXECUTION, ResolveResult(True, Reply(text="C")), Reply, FORMAT)
        self.assertEqual(Reply.writes, 1)
        for result in (ResolveResult(True, Reply(text="ok")), ResolveResult(False, error="issue"), ResolveResult(True)):
            checked = ProtectedResponse.encode(EXECUTION, result, Reply, FORMAT)
            outcome = CompletedOutcome(result_json=checked.wire)
            self.assertEqual(checked.decode(EXECUTION, outcome.result_json, Reply), result)
            with self.assertRaises(RestoreFailure):
                checked.decode(EXECUTION, outcome.result_json, Text)
            if result.data is not None:
                with patch.object(Reply, "normalize", True), self.assertRaises(RestoreFailure):
                    checked.decode(EXECUTION, outcome.result_json, Reply)

    def test_terminal_replay_requires_same_outcome_and_final_revision(self):
        result = ResolveResult(True, Reply(text="ok"))
        response = ProtectedResponse.encode(EXECUTION, result, Reply, FORMAT)
        intent = ExecutionStopIntent(store_id=UUID(int=1), execution_id=EXECUTION, stop_revision=2,
                                     outcome=CompletedOutcome(result_json=response.wire))
        saved = Checkpoint(3, ExecutionResponseStatus.COMPLETED, b"", intent, 3)
        self.assertEqual(terminal_result(saved, EXECUTION, Reply, protected=response), result)
        with patch.object(Reply, "normalize", True), self.assertRaises(RestoreFailure):
            terminal_result(saved, EXECUTION, Reply, protected=response)
        with self.assertRaises(RestoreFailure):
            terminal_result(replace(saved, final_revision=None), EXECUTION, Reply, protected=response)
        failed = ExecutionStopIntent(store_id=intent.store_id, execution_id=EXECUTION, stop_revision=intent.stop_revision,
                                     outcome=FailedOutcome(diagnostic="C"))
        saved = replace(saved, stop_intent=failed, status=InvocationStatus.FAILED)
        proof = ProtectedFailure.capture(EXECUTION, "C", FORMAT)
        self.assertEqual(terminal_result(saved, EXECUTION, Reply, protected=proof), Failed("C"))
        with self.assertRaises(RestoreFailure):
            terminal_result(saved, EXECUTION, Reply, protected=ProtectedFailure.capture(EXECUTION, "c", FORMAT))
        with self.assertRaises(RestoreFailure):
            terminal_result(saved, EXECUTION, Reply, protected=response)

    def test_invalid_state_and_input_are_reported_before_dispatch(self):
        _, plan = compiled()
        coordinator = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, Payload(),
                                                    protected=ProtectedValues(EXECUTION, FORMAT))
        root = coordinator.graph.records[coordinator.graph.root]
        coordinator.begin(root)
        bad = Call(CallKey("count"), COUNT, Text(text="wrong subclass"), PipelineState.model_construct())
        with self.assertRaises(TypeError) as failure:
            coordinator.finish(root, root.identity(), StepEffect(step=bad))
        issues, = failure.exception.args
        self.assertEqual([(issue.check, issue.code, issue.field) for issue in issues],
                         [(StepCheck.STATE, "schema_mismatch", None), (StepCheck.INPUT, "schema_mismatch", None)])
        self.assertIsNone(root.continuation)
        self.assertFalse(coordinator.children(root, root.step_index))

    def test_standard_checkpoint_needs_no_evidence_and_keeps_wire(self):
        _, plan = compiled()
        ordinary = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, Payload())
        protected = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, Payload(),
                                                 protected=ProtectedValues(EXECUTION, FORMAT))
        blob = CheckpointCodec.encode(ordinary.graph)
        self.assertEqual(CheckpointCodec.encode(protected.graph), blob)
        self.assertEqual(CheckpointCodec.encode(CheckpointCodec.decode(blob, plan)), blob)

    def test_slot_selector_and_checked_path_cannot_diverge(self):
        _, _, _, record, _ = dispatched()
        for slot in InvocationSlot:
            self.assertEqual(slot.path.root, ModelIdentity.of(InvocationRecord))
            self.assertEqual(slot.path, CheckedPath.root(InvocationRecord).field(slot.field).freeze())
            segment, = slot.path.segments
            assert isinstance(segment, FieldSegment)
            self.assertEqual(slot.field.select(record), getattr(record, segment.name))
        with self.assertRaises(AttributeError):
            setattr(InvocationSlot.TERMINAL, "field", InvocationSlot.INPUT.field)

    def test_graph_supplies_initial_pass_and_transition(self):
        _, plan = compiled()
        ordinary = InvocationCoordinator.create(plan, EXECUTION, REVISION, Pipeline.id, 10, None)
        graph = ordinary.graph
        graph.records.clear()
        graph.pass_number = 7
        evidence = ProtectedValues(EXECUTION, FORMAT)
        evidence.start(graph)
        evidence.check_graph(graph)
        graph.pass_number = 10
        evidence.next_pass(graph, set())
        evidence.check_graph(graph)
        graph.pass_number = 8
        with self.assertRaises(RestoreFailure):
            evidence.check_graph(graph)

    def test_same_identity_different_classes_on_first_and_later_decode(self):
        first = Envelope(nested=Text(text="C"))
        other = Envelope(nested=OtherText(text="C"))
        self.assertEqual(project(first, Envelope).data, project(other, Envelope).data)
        self.assertNotEqual(project(first, Envelope), project(other, Envelope))
        with self.assertRaisesRegex(ValueError, "codec changed"):
            ProtectedResponse.encode(EXECUTION, ResolveResult(True, other), Envelope, FORMAT)
        proof = ProtectedResponse.encode(EXECUTION, ResolveResult(True, first), Envelope, FORMAT)
        with patch.object(Envelope, "change_variant", True), self.assertRaises(RestoreFailure):
            proof.decode(EXECUTION, proof.wire, Envelope)

    def test_explicit_version_is_part_of_all_fingerprints(self):
        result = ResolveResult(True, Text(text="C"))
        first = ProtectedResponse.encode(EXECUTION, result, Text, FORMAT)
        second = ProtectedResponse.encode(EXECUTION, result, Text, OTHER_FORMAT)
        self.assertEqual(first.wire, second.wire)
        self.assertNotEqual(first.digest, second.digest)
        self.assertNotEqual(ProtectedFailure.capture(EXECUTION, "C", FORMAT).digest,
                            ProtectedFailure.capture(EXECUTION, "C", OTHER_FORMAT).digest)
