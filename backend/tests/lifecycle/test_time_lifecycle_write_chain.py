"""Accepted mixed composition: contracts, wire, real CALL and shared publication."""
import json
import asyncio
import unittest
from typing import Literal
from dataclasses import replace
from unittest.mock import patch

from pydantic import ValidationError

from app.application.lifecycle.changes.createPipelineOpenPipeline import LifecycleCreatePipelineOpenPipeline
from app.application.lifecycle.contracts.preparationBinding import LifecyclePreparationBinding
from app.application.lifecycle.publication.sectionPipelineOpenPipeline import LifecycleSectionPipelineOpenPipeline
from app.application.patch.encoding.sectionFingerprint import SectionFingerprint
from app.application.publication.errors import PublicationInfrastructureError
from app.application.publication.errors import UnknownCommitOutcome
from app.application.worldSnapshot.contracts.commitScope import CommitScope
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
from app.application.worldSnapshot.errors import SnapshotPublicError, SnapshotOperationCancelledError, SnapshotReceiptContractError
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled, OperationCancellationReason
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError, SnapshotOperationCancelledNodeError
from app.dataModel.worldSnapshot.errors.publicFault import SnapshotPublicFault, SnapshotPublicOperation, SnapshotPublicFailureKind
from app.dataModel.worldSnapshot.results.publication import WorldCasResult
from app.dataModel.worldSnapshot.metadata.envelope import WorldSnapshotMetadata
from app.db.guardedConnection import GuardedConnection
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.fields.fieldRef import FieldRef
from app.dataModel.lifecycle.results.applyIssue import LifecycleApplyCode, LifecycleApplyIssue
from app.dataModel.time.results.commit import TimeCommitIssueCode, TimeCommitRelationIssue
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.dataModel.time.results.refusal import TimeSectionRefused
from app.application.time.composition.factory import make_time_advance_pipeline
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationPhase
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.lifecycle.operations.kind import LifecycleOperation
from app.dataModel.lifecycle.results.errors import LifecycleSectionRefused
from app.dataModel.patch.sections.dependency import PreparedSectionDependency
from app.dataModel.time.changes.advance import PrepareAdvance
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection, TimeAdvanceSection
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.storage.state import PublicationTimeState, TimeClockState
from app.dataModel.time.values.duration import TimeDuration
from app.dataModel.time.values.point import TimePoint
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.db.models.timeStates import TimePublicationRow, TimeSnapshotRow
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from tests.lifecycle.support import mixedContracts as m, domainSections as d
from tests.lifecycle.support.subjectMock import MockSubjectProducerA
from tests.lifecycle.support.evidenceBuilder import MockLifecycleEvidenceBuilderA
from tests.lifecycle.support.timeLifecycleComposition import BINDING, SqliteTimeLifecycleComposition
from tests.lifecycle.support.timeLifecycleContracts import (
    TimeLifecycleAssemblyInput, TimeLifecyclePatchSet, TimeLifecycleChangesInput,
    TimeLifecyclePrepareState, TimeLifecycleWriteState, TimeLifecycleSnapshotApplyResult,
)
from tests.lifecycle.support.timeLifecycleManifest import TIME_LIFECYCLE_MANIFEST
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleDiagnostic
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleSection
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.encoding.canonicalCodec import encode, content_digest, merge_manifests
from app.dataModel.encoding.schemaManifest import CanonicalSchemaManifest, RegisteredTypeEntry, CanonicalTypeKind
from tests.lifecycle.support.snapshotContracts import MockSnapshotApplyResult
from tests.lifecycle.test_preparation import policy
from tests.snapshotCore.support.fixtures import SnapshotTestBundle, live_database, live_started, run_async
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.graphs.graphCompiler import GraphCompiler
from app.application.engine.runtime.dag.dagExecutor import DAGExecutor
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.engine.runtime.invocations.checkpointCodec import CheckpointCodec
from app.application.engine.contracts.invocation.executionStore import Claim, RestoreFailure
from app.application.engine.nodes.time.prepareTimeAdvanceNode import PrepareTimeAdvanceNode
from app.application.engine.nodes.time.prepareTimeSectionNode import PrepareTimeSectionNode
from app.application.engine.nodes.time.prepareTimeChangesNode import PrepareTimeChangesNode
from app.application.engine.nodes.time import registration as time_registration
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord, InvocationStatus, ExecutionCheckpointStatus
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from app.dataModel.time.results.errors import TimeAdvanceMustBePositive
from tests.dag_typing.fixtures import GraphBindings, GraphRuleState
from tests.lifecycle.support.nodeContracts import SECTIONAB_CONTRACT, SectionNodeInputAB
from tests.lifecycle.support.nodes.lifecycle.sectionABNode import SectionABNode
from tests.lifecycle.support.nodes.patchSet.assembleTimeLifecyclePatchSetNode import AssembleTimeLifecyclePatchSetNode
from tests.lifecycle.support.nodes.patchSet.timeLifecycleRegistration import register_time_lifecycle_assemble_patch_set
from tests.lifecycle.support.nodes.snapshot.applyTimeLifecycleSnapshotNode import ApplyTimeLifecycleSnapshotNode
from tests.lifecycle.support.nodes.snapshot.timeLifecycleRegistration import register_time_lifecycle_apply_snapshot
from tests.lifecycle.support.nodes.writeChanges.prepareTimeLifecycleChangesNode import PrepareTimeLifecycleChangesNode
from tests.lifecycle.support.nodes.writeChanges.writeTimeLifecycleChangesNode import WriteTimeLifecycleChangesNode
from tests.lifecycle.support.nodes.writeChanges.timeLifecycleRegistration import register_time_lifecycle_write_orchestrators
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleWriteOutput
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecyclePrepareOutput, TimeLifecycleAssembleOutput
from app.application.engine.contracts.invocation.resumeEvent import CallResults, CallSuccess, ReturnedCall
from tests.lifecycle.support.nodes.writeChanges.prepareTimeLifecycleChangesNode import LIFECYCLE_KEY, LIFECYCLE_TARGET, TIME_TARGET
from tests.lifecycle.support.nodes.writeChanges.writeTimeLifecycleChangesNode import PREPARE_KEY, PREPARE_TARGET, ASSEMBLE_TARGET
from tests.time.test_advance_caller import Paused

type CheckpointStage = Literal["lifecycle", "time", "prepare", "assemble", "apply"]
def request_for(composition: SqliteTimeLifecycleComposition, base: WorldPublicationRef,
                *, duration: int = 1, missing_evidence: bool = False) -> TimeLifecycleChangesInput:
    assert base.active_timeline_id is not None
    fingerprint = SectionFingerprint(composition.registry).fingerprint
    entity = m.RefA(kind="test_entity_a", entity_uid="entity-a")
    produced = MockSubjectProducerA().prepare(d.PrepareMockSubjectA(publication=base, operation_id="publish",
        batches=(d.MockBatchA(mutations=tuple(d.MockMutationA(entity=entity, slot=slot, before=None,
            after=True, action_uid="action") for slot in ("primary", "index"))),)))
    assert isinstance(produced, d.PreparedMockSubjectA)
    create = m.CreateRequestA(intent=m.CreateIntentA(entity=entity, change_uid="create-a",
        reason=m.TestAReason(reason_id="test_a_action", action_uid="action", operation=LifecycleOperation.CREATE)),
        capture=m.CaptureA(publication=base, entities=(m.AbsentA(entity=entity),), last_transitions=()),
        admission=produced.admissions[0])
    change = LifecycleCreatePipelineOpenPipeline(binding=LifecyclePreparationBinding(m.CreateRequestA, m.CreateA),
        policy=policy()).prepare_create(create)
    assert isinstance(change, m.CreateA)
    evidence = MockLifecycleEvidenceBuilderA().build(d.BuildMockEvidenceA(section=produced.section,
        dependency=PreparedSectionDependency(section_key=produced.section.header.key,
            section_fingerprint=fingerprint(produced.section)),
        links=tuple(d.MockEffectLinkA(change_uid="create-a", effect=effect) for effect in produced.admissions[0].effects)))
    assert not isinstance(evidence, LifecycleSectionRefused)
    return TimeLifecycleChangesInput(
        time_request=PrepareAdvance(operation_id="publish", base=TimeCapture(publication=base,
            point=TimePoint(world_uid=base.world_uid, timeline_id=base.active_timeline_id, seconds=0, nanoseconds=5)),
            duration=TimeDuration(seconds=duration, nanoseconds=0)),
        section_request=m.PrepareLifecycleSectionAB(operation_id="publish", expected_world=base,
            changes=(change,), domain_evidence=() if missing_evidence else evidence),
        subject_section=produced.section,
        assembly_input=TimeLifecycleAssemblyInput(format_version=1, operation_id="publish",
            preparation_fingerprint="c" * 64, world_uid=base.world_uid, timeline_id=base.active_timeline_id,
            turn_id=1, expected_world=base, expected_players=(), sections=()))


def full_request(composition: SqliteTimeLifecycleComposition, request: TimeLifecycleChangesInput) -> TimeLifecycleAssemblyInput:
    lifecycle = LifecycleSectionPipelineOpenPipeline(binding=composition.lifecycle_binding).prepare_section(request.section_request)
    assert isinstance(lifecycle, m.LifecycleSectionAB)
    pipeline = make_time_advance_pipeline()
    proposal = pipeline.prepare_advance(request.time_request)
    from app.dataModel.time.changes.advance import TimeAdvanceProposal
    assert isinstance(proposal, TimeAdvanceProposal)
    time = pipeline.prepare_section(PrepareTimeAdvanceSection(operation_id=request.time_request.operation_id,
        expected_world=request.time_request.base.publication, proposal=proposal))
    assert isinstance(time, TimeAdvanceSection)
    return TimeLifecycleAssemblyInput.model_validate({**request.assembly_input.model_dump(),
        "sections": (request.subject_section, lifecycle, time)})


async def setup(bundle: SnapshotTestBundle) -> tuple[SqliteTimeLifecycleComposition, TimeLifecycleChangesInput]:
    base = WorldPublicationRef.model_validate(await live_started(bundle))
    access = bundle[5].writer_claims.access
    composition = SqliteTimeLifecycleComposition(bundle, access)
    request = request_for(composition, base)
    stored = PublicationTimeState(publication=base, state=TimeClockState(point=request.time_request.base.point))
    async with bundle[1].transaction("fixture") as scope:
        await access.all_rows(scope, TimePublicationRow,
            "INSERT INTO time_publication_states(publication_id,payload) VALUES (?,?) RETURNING publication_id,payload",
            (base.publication_id, stored.model_dump_json()))
    await composition.prepare_operation()
    return composition, request


def runtime(composition: SqliteTimeLifecycleComposition, request: TimeLifecycleChangesInput) -> tuple[DAGExecutor, ExecutionPlan]:
    registry, bindings = NodeRegistry(), GraphBindings()
    registry.register_python(SectionABNode, PythonNodeExecutor, SECTIONAB_CONTRACT)
    registry.register_python(PrepareTimeAdvanceNode, PythonNodeExecutor, time_registration.PREPARE_TIME_ADVANCE_CONTRACT)
    registry.register_python(PrepareTimeSectionNode, PythonNodeExecutor, time_registration.PREPARE_TIME_SECTION_CONTRACT)
    registry.register_resumable(PrepareTimeChangesNode, PythonNodeExecutor, time_registration.PREPARE_TIME_CHANGES_CONTRACT)
    register_time_lifecycle_assemble_patch_set(registry)
    register_time_lifecycle_apply_snapshot(registry)
    register_time_lifecycle_write_orchestrators(registry)
    pipeline = make_time_advance_pipeline()
    nodes = (WriteTimeLifecycleChangesNode(), PrepareTimeLifecycleChangesNode(), PrepareTimeChangesNode(),
        PrepareTimeAdvanceNode(pipeline=pipeline), PrepareTimeSectionNode(pipeline=pipeline),
        SectionABNode(ready_input=SectionNodeInputAB(request=request.section_request),
            pipeline=LifecycleSectionPipelineOpenPipeline(binding=composition.lifecycle_binding)),
        AssembleTimeLifecyclePatchSetNode(assembler=composition.assembler),
        ApplyTimeLifecycleSnapshotNode(snapshot=composition.service))
    bindings.nodes.update({node.id: node for node in nodes})
    compiler = GraphCompiler(registry, bindings, compile_rules=lambda _: (), evaluate_rules=lambda _node, _state: True)
    compiler.precompile()
    return DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()), {PythonNodeExecutor: PythonNodeExecutor()}), \
        compiler.compile(GraphRuleState(), invocation_root=WriteTimeLifecycleChangesNode.id)


async def execute(composition: SqliteTimeLifecycleComposition, request: TimeLifecycleChangesInput) -> tuple[InvocationRecord, InvocationGraph]:
    executor, plan = runtime(composition, request)
    store, key = MemoryExecutionStore(), ExecutionId("mixed")
    result = await executor.run_invocation(plan, key, WriteTimeLifecycleChangesNode.id, PlanRevision("1"), store,
        owner="test", workers=1, invocation_limit=20, input=request)
    return result, await CheckpointCodec.restore((await store.load(key)).blob, plan)


class MixedContractTests(unittest.TestCase):
    def test_wrong_call_target_result_and_strict_envelopes(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                _composition, request = await setup(bundle)
                prepare = PrepareTimeLifecycleChangesNode()
                write = WriteTimeLifecycleChangesNode()
                state = TimeLifecyclePrepareState(request=request, stage="lifecycle", lifecycle_section=None)
                write_state = TimeLifecycleWriteState(request=request, stage="prepare")
                for target in (LIFECYCLE_TARGET, TIME_TARGET):
                    with self.assertRaises(TypeError):
                        await prepare.resume(state, CallResults((ReturnedCall(LIFECYCLE_KEY, target, CallSuccess(request)),)))
                for target in (PREPARE_TARGET, ASSEMBLE_TARGET):
                    with self.assertRaises(TypeError):
                        await write.resume(write_state, CallResults((ReturnedCall(PREPARE_KEY, target, CallSuccess(request)),)))
                for model in (TimeLifecyclePrepareOutput, TimeLifecycleAssembleOutput, TimeLifecycleWriteOutput):
                    for wire in ({}, {"value": None}, {"value": request.model_dump(mode="json")}, {"value": None, "extra": 1}):
                        with self.assertRaises(ValidationError):
                            model.model_validate(wire)
                        with self.assertRaises(ValidationError):
                            model.model_validate_json(json.dumps(wire))
                for model, value in ((TimeLifecyclePrepareState, state), (TimeLifecycleWriteState, write_state)):
                    for field, wrong in (("stage", "unknown"), ("extra", 1), ("request", None)):
                        with self.assertRaises(ValidationError):
                            model.model_validate({**value.model_dump(), field: wrong})
                        with self.assertRaises(ValidationError):
                            model.model_validate_json(json.dumps({**value.model_dump(mode="json"), field: wrong}))
        run_async(check())

    def test_terminal_diagnostic_closure_and_foreign_root(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                full = full_request(composition, request)
                time_section = full.sections[2]
                assert isinstance(time_section, TimeAdvanceSection)
                path = CheckedPath.root(m.LifecycleSectionAB).field(FieldRef(lambda: m.LifecycleSectionAB,
                    lambda value: value.patches)).freeze()
                subject_path = CheckedPath.root(d.TestDomainSectionA).field(FieldRef(lambda: d.TestDomainSectionA,
                    lambda value: value.patches)).freeze()
                diagnostics: tuple[TimeLifecycleDiagnostic | SnapshotApplyRelationIssue, ...] = (
                    LifecycleApplyIssue(code=LifecycleApplyCode.EVIDENCE_MISMATCH, path=path, message="evidence"),
                    d.MockSubjectIssue(code=d.MockSubjectCode.SUBJECT_BEFORE_MISMATCH, path=subject_path, message="before"),
                    TimeCommitRelationIssue(code=TimeCommitIssueCode.STATE_MISMATCH,
                        request=PrepareTimeAdvanceSection(operation_id="publish", expected_world=request.time_request.base.publication,
                            proposal=time_section.patches[0].proposal), observed=time_section.patches[0].proposal.interval.end),
                    SnapshotApplyRelationIssue(code=SnapshotApplyCode.WORLD_EXPECTATION_MISMATCH,
                        section_key=None, player_uid=None, artifact=None),
                )
                for category in (Outcome.REJECTED, Outcome.CONFLICT):
                    for diagnostic in diagnostics:
                        result = TimeLifecycleSnapshotApplyResult(category=category, operation_id="publish",
                            request_fingerprint="b" * 64, committed=None, diagnostics=(diagnostic,))
                        row = composition.terminal_codec.encode(result)
                        restored = composition.terminal_codec.decode(row)
                        self.assertEqual(restored, result)
                        assert isinstance(restored, TimeLifecycleSnapshotApplyResult)
                        self.assertIs(type(restored.diagnostics[0]), type(diagnostic))
                        record = BINDING.record_model(operation_id="publish", world_uid="w1", kind=OperationKind.SNAPSHOT_APPLY,
                            preparation_fingerprint="c" * 64, publication_fingerprint="b" * 64, phase=OperationPhase.TERMINAL,
                            fence=1, leased_artifacts=(), terminal=result)
                        self.assertEqual(BINDING.record_model.model_validate_json(record.model_dump_json()), record)
                        for field, wrong in (("fence", "1"), ("terminal", None), ("extra", 1)):
                            with self.assertRaises(ValidationError):
                                BINDING.record_model.model_validate({**record.model_dump(), field: wrong})
                            with self.assertRaises(ValidationError):
                                BINDING.record_model.model_validate_json(json.dumps({**record.model_dump(mode="json"), field: wrong}))
                foreign = MockSnapshotApplyResult(category=Outcome.CONFLICT, operation_id="publish",
                    request_fingerprint="b" * 64, committed=None, diagnostics=(diagnostics[-1],))
                data = encode(foreign, TIME_LIFECYCLE_MANIFEST)
                row = composition.terminal_codec.encode(TimeLifecycleSnapshotApplyResult(category=Outcome.CONFLICT,
                    operation_id="publish", request_fingerprint="b" * 64, committed=None, diagnostics=(diagnostics[-1],)))
                with self.assertRaises(PublicationInfrastructureError):
                    composition.terminal_codec.decode(replace(row, outcome_data=data, outcome_checksum=content_digest(data).hex()))
                with self.assertRaises(ValueError):
                    merge_manifests(TIME_LIFECYCLE_MANIFEST, CanonicalSchemaManifest(entries=(RegisteredTypeEntry(
                        type_id=94092, python_type=MockSnapshotApplyResult, kind=CanonicalTypeKind.RECORD),)))
        run_async(check())

    def test_input_states_and_canonical_binding(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                full = full_request(composition, request)
                lifecycle = full.sections[1]
                assert isinstance(lifecycle, m.LifecycleSectionAB)
                for state in (TimeLifecyclePrepareState(request=request, stage="lifecycle", lifecycle_section=None),
                              TimeLifecyclePrepareState(request=request, stage="time", lifecycle_section=lifecycle)):
                    self.assertEqual(type(state).model_validate_json(state.model_dump_json()), state)
                for stage in ("prepare", "assemble", "apply"):
                    state = TimeLifecycleWriteState(request=request, stage=stage)
                    self.assertEqual(TimeLifecycleWriteState.model_validate_json(state.model_dump_json()), state)
                for stage, section in (("lifecycle", lifecycle), ("time", None)):
                    with self.assertRaises(ValidationError):
                        TimeLifecyclePrepareState.model_validate(dict(request=request, stage=stage, lifecycle_section=section))
                    wire = dict(request=request.model_dump(mode="json"), stage=stage,
                        lifecycle_section=section.model_dump(mode="json") if section else None)
                    with self.assertRaises(ValidationError):
                        TimeLifecyclePrepareState.model_validate_json(json.dumps(wire))
                invalid: tuple[dict[str, object], ...] = (
                    {**request.model_dump(), "assembly_input": full},
                    {**request.model_dump(), "extra": 1},
                    {**request.model_dump(), "time_request": None},
                    {key: value for key, value in request.model_dump().items() if key != "subject_section"},
                )
                for data in invalid:
                    with self.assertRaises(ValidationError):
                        TimeLifecycleChangesInput.model_validate(data)
                wire = request.model_dump(mode="json")
                wire["assembly_input"] = full.model_dump(mode="json")
                with self.assertRaises(ValidationError):
                    TimeLifecycleChangesInput.model_validate_json(json.dumps(wire))
                assembled = composition.assembler.assemble(full)
                assert isinstance(assembled, TimeLifecyclePatchSet)
                self.assertEqual(composition.codec.decode(composition.codec.encode(assembled)), assembled)
                self.assertEqual(tuple(type(s) for s in assembled.sections),
                    (d.TestDomainSectionA, m.LifecycleSectionAB, TimeAdvanceSection))
                self.assertEqual(request.assembly_input.sections, ())
                self.assertEqual(full.model_dump(exclude={"sections"}), request.assembly_input.model_dump(exclude={"sections"}))
                self.assertIs(composition.operations.result_binding, BINDING)
                self.assertIs(composition.terminal_codec.result_binding, BINDING)
                roots = {e.python_type: e.type_id for e in TIME_LIFECYCLE_MANIFEST.entries}
                self.assertEqual(roots[TimeLifecycleSnapshotApplyResult], 94092)
                self.assertEqual(len(roots), len(TIME_LIFECYCLE_MANIFEST.entries))
        run_async(check())


class MixedPublicationTests(unittest.TestCase):
    def test_commit_record_and_reopen_exact_replay(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                prepared = full_request(composition, request)
                value = composition.assembler.assemble(prepared)
                assert isinstance(value, TimeLifecyclePatchSet)
                commit = bundle[1].driver.commit
                publication_commits = 0
                async def count_publication_commit(conn: GuardedConnection) -> bool:
                    nonlocal publication_commits
                    result = await commit(conn)
                    if time_write.await_count:
                        publication_commits += 1
                    return result
                with patch.object(composition.time_store, "append", wraps=composition.time_store.append) as time_write, \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes, \
                     patch.object(bundle[1].driver, "commit", side_effect=count_publication_commit):
                    result = await composition.service.apply(value)
                    self.assertEqual(time_write.await_count, 1)
                    self.assertEqual(writes.await_count, 2)
                self.assertEqual(publication_commits, 1)
                self.assertIs(result.category, Outcome.COMMITTED)
                assert result.committed is not None
                metadata = await bundle[4].read(result.committed.world_snapshot)
                assert isinstance(metadata, WorldSnapshotMetadata)
                self.assertEqual(metadata.operation_id, value.operation_id)
                self.assertEqual(metadata.turn_id, value.turn_id)
                self.assertEqual({entry.state.section_key for entry in metadata.states},
                    {section.header.key for section in value.sections})
                self.assertEqual({entry.history.section_key for entry in metadata.history},
                    {section.header.key for section in value.sections})
                self.assertTrue(all(entry.state.snapshot == result.committed.world_snapshot for entry in metadata.states))
                self.assertTrue(all(entry.artifacts == () for entry in (*metadata.states, *metadata.history)))
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(len(await composition.rows.read(result.committed.publication, scope)), 2)
                record = await composition.operations.read("publish")
                assert record is not None
                self.assertIs(type(record), OperationRecord[TimeLifecycleSnapshotApplyResult])
                self.assertIs(record.phase, OperationPhase.TERMINAL)
                self.assertEqual(record.terminal, result)
                self.assertEqual(type(record).model_validate(record), record)
                self.assertEqual(type(record).model_validate_json(record.model_dump_json()), record)
                row = composition.terminal_codec.encode(result)
                self.assertEqual(composition.terminal_codec.decode(row), result)
                for corrupt in (replace(row, format_version=2), replace(row, outcome_checksum="0" * 64),
                                replace(row, operation_id="foreign"), replace(row, category="conflict")):
                    with self.assertRaises(PublicationInfrastructureError):
                        composition.terminal_codec.decode(corrupt)
                async with live_database(bundle[0].path, seed=False) as reopened:
                    fresh = SqliteTimeLifecycleComposition(reopened, reopened[5].writer_claims.access)
                    with patch.object(fresh.rows, "append", side_effect=AssertionError("replay write")), \
                         patch.object(fresh.time_store, "append", side_effect=AssertionError("replay Time")), \
                         patch.object(fresh.staging, "finish_preparation", side_effect=AssertionError("replay finish")):
                        self.assertEqual(await fresh.service.apply(value), result)
                    self.assertEqual((await fresh.operations.read("publish")), record)
        run_async(check())

    def test_late_time_and_metadata_failures_rollback_all_rows(self) -> None:
        async def check(metadata: bool) -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                value = composition.assembler.assemble(full_request(composition, request))
                assert isinstance(value, TimeLifecyclePatchSet)
                target = bundle[4] if metadata else composition.time_store
                with patch.object(target, "append", side_effect=RuntimeError("late fault")), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes:
                    with self.assertRaises(RuntimeError):
                        await composition.service.apply(value)
                    self.assertEqual(writes.await_count, 2)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await composition.rows.access.all_rows(scope, TimeSnapshotRow,
                        "SELECT snapshot_id,payload FROM test_lifecycle_sections"), [])
                    self.assertEqual(await composition.rows.access.all_rows(scope, TimeSnapshotRow, "SELECT * FROM time_snapshot_states"), [])
                    self.assertEqual(await composition.rows.access.all_rows(scope, TimeSnapshotHistoryRow, "SELECT * FROM time_snapshot_history"), [])
                self.assertEqual(await bundle[2].read("w1"), request.assembly_input.expected_world)
                record = await composition.operations.read("publish")
                assert record is not None
                self.assertIsNone(record.terminal)
        for metadata in (False, True):
            with self.subTest(metadata=metadata):
                run_async(check(metadata))


class MixedExecutorTests(unittest.TestCase):
    def test_actual_calls_commit_and_refusal_stop(self) -> None:
        async def check(mode: Literal["commit", "lifecycle", "time", "assembly"]) -> None:
            async with live_database() as bundle:
                composition, original = await setup(bundle)
                base = original.assembly_input.expected_world
                request = request_for(composition, base, duration=0 if mode == "time" else 1,
                    missing_evidence=mode == "lifecycle")
                if mode == "assembly":
                    operands = {**request.assembly_input.model_dump(), "world_uid": "foreign", "operation_id": "foreign-op"}
                    request = TimeLifecycleChangesInput.model_validate({**request.model_dump(),
                        "assembly_input": TimeLifecycleAssemblyInput.model_validate(operands)})
                with patch.object(composition.assembler, "assemble", wraps=composition.assembler.assemble) as assembly, \
                     patch.object(composition.service, "apply", wraps=composition.service.apply) as apply:
                    result, graph = await execute(composition, request)
                    self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                    output = TimeLifecycleWriteOutput.model_validate_json(result.terminal_payload()).value
                    ids = [record.node_id for record in graph.records.values()]
                    if mode == "commit":
                        assert isinstance(output, TimeLifecycleSnapshotApplyResult)
                        self.assertIs(output.category, Outcome.COMMITTED)
                        self.assertEqual(len(ids), 8)
                        self.assertEqual(ids, [WriteTimeLifecycleChangesNode.id, PrepareTimeLifecycleChangesNode.id,
                            SectionABNode.id, PrepareTimeChangesNode.id, PrepareTimeAdvanceNode.id, PrepareTimeSectionNode.id,
                            AssembleTimeLifecyclePatchSetNode.id, ApplyTimeLifecycleSnapshotNode.id])
                        prepared_record = next(record for record in graph.records.values() if record.node_id == PrepareTimeLifecycleChangesNode.id)
                        full = TimeLifecyclePrepareOutput.model_validate_json(prepared_record.terminal_payload()).value
                        assert isinstance(full, TimeLifecycleAssemblyInput)
                        self.assertEqual(full, full_request(composition, request))
                        assembly.assert_called_once()
                        apply.assert_awaited_once()
                    elif mode == "lifecycle":
                        self.assertIsInstance(output, LifecycleSectionRefused)
                        self.assertNotIn(PrepareTimeChangesNode.id, ids)
                        assembly.assert_not_called()
                        apply.assert_not_awaited()
                    elif mode == "time":
                        self.assertIsInstance(output, TimeAdvanceMustBePositive)
                        assembly.assert_not_called()
                        apply.assert_not_awaited()
                    else:
                        assert isinstance(output, PatchSetAssemblyRefused)
                        from app.dataModel.patch.validation.invariantDetails import PatchSetInvariantCode
                        from app.dataModel.fields.validatedFieldPath import ModelIdentity
                        self.assertEqual([issue.details.code for issue in output.diagnostics],
                            [PatchSetInvariantCode.WORLD_MISMATCH] + [PatchSetInvariantCode.PATCH_OPERATION_MISMATCH] * 3)
                        self.assertTrue(all(issue.path.root == ModelIdentity.of(TimeLifecycleAssemblyInput)
                            for issue in output.diagnostics))
                        assembly.assert_called_once()
                        apply.assert_not_awaited()
                    self.assertEqual(request.assembly_input.sections, ())
        for mode in ("commit", "lifecycle", "time", "assembly"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_json_checkpoint_restart_both_prepare_and_three_write_phases(self) -> None:
        async def check(stage: CheckpointStage, preparation: bool,
                        mode: Literal["success", "refusal", "fault", "durable", "runtime", "cancel"] = "success") -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                if mode == "refusal":
                    request = request_for(composition, request.assembly_input.expected_world,
                        missing_evidence=stage == "lifecycle", duration=0 if stage in ("time", "prepare") else 1)
                    if stage == "assemble":
                        request = TimeLifecycleChangesInput.model_validate({**request.model_dump(), "assembly_input":
                            {**request.assembly_input.model_dump(), "operation_id": "foreign"}})
                executor, plan = runtime(composition, request)
                store, key = MemoryExecutionStore(), ExecutionId("mixed-restart")
                checkpoint = store.checkpoint
                async def pause(claim: Claim, revision: int, status: ExecutionCheckpointStatus, blob: bytes) -> int:
                    saved = await checkpoint(claim, revision, status, blob)
                    graph = InvocationGraph.model_validate_json(blob)
                    target = PrepareTimeLifecycleChangesNode.id if preparation else WriteTimeLifecycleChangesNode.id
                    for record in graph.records.values():
                        if record.node_id == target and record.status is InvocationStatus.WAITING_CALLS and record.continuation is not None:
                            state = (TimeLifecyclePrepareState.model_validate_json(record.continuation) if preparation else
                                TimeLifecycleWriteState.model_validate_json(record.continuation))
                            if state.stage == stage:
                                raise Paused()
                    return saved
                with patch.object(store, "checkpoint", side_effect=pause):
                    with self.assertRaises(Paused):
                        await executor.run_invocation(plan, key, WriteTimeLifecycleChangesNode.id, PlanRevision("1"), store,
                            owner="before", workers=1, invocation_limit=20, input=request)
                saved = await store.load(key)
                graph = await CheckpointCodec.restore(saved.blob, plan)
                self.assertTrue(any(record.continuation is not None for record in graph.records.values()))
                incompatible = graph.model_dump(mode="json")
                incompatible["registry"] = []
                with self.assertRaises(RestoreFailure):
                    await CheckpointCodec.restore(json.dumps(incompatible).encode(), plan)
                fresh = MemoryExecutionStore()
                await fresh.create(key, saved.blob)
                executor, plan = runtime(composition, request)
                fault = SnapshotPublicFault(operation=SnapshotPublicOperation.APPLY, kind=SnapshotPublicFailureKind.OUTCOME_UNKNOWN,
                    operation_id="publish", request_fingerprint="b" * 64, input_issues=())
                cancelled = OperationCancelled(operation_id="publish", reason=OperationCancellationReason.REQUESTED)
                failures: dict[Literal["success", "refusal", "fault", "durable", "runtime", "cancel"], BaseException] = {"fault": SnapshotPublicError(fault),
                    "durable": SnapshotOperationCancelledError(cancelled), "runtime": RuntimeError("after restore"),
                    "cancel": asyncio.CancelledError()}
                with patch.object(composition.service, "apply", wraps=composition.service.apply, side_effect=failures.get(mode)) as apply:
                    result = await executor.run_invocation(plan, key, WriteTimeLifecycleChangesNode.id, PlanRevision("1"), fresh,
                        owner="after", workers=1, invocation_limit=20)
                    if mode == "refusal":
                        apply.assert_not_awaited()
                if mode in failures:
                    self.assertIs(result.status, InvocationStatus.CANCELLED if mode == "cancel" else InvocationStatus.FAILED)
                    if mode == "fault":
                        self.assertEqual(SnapshotPublicNodeError.model_validate_json(result.terminal_payload()).fault, fault)
                    elif mode == "durable":
                        self.assertEqual(SnapshotOperationCancelledNodeError.model_validate_json(result.terminal_payload()).outcome, cancelled)
                    else:
                        self.assertIsNone(result.terminal)
                else:
                    self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                    output = TimeLifecycleWriteOutput.model_validate_json(result.terminal_payload()).value
                    if mode == "refusal":
                        self.assertIsInstance(output, (LifecycleSectionRefused, TimeAdvanceMustBePositive, PatchSetAssemblyRefused))
                    else:
                        assert isinstance(output, TimeLifecycleSnapshotApplyResult)
                        self.assertIs(output.category, Outcome.COMMITTED)
                final = await CheckpointCodec.restore((await fresh.load(key)).blob, plan)
                if mode != "refusal":
                    self.assertEqual(len(final.records), 8)
        success_cases: tuple[tuple[bool, tuple[CheckpointStage, ...]], ...] = (
            (True, ("lifecycle", "time")), (False, ("prepare", "assemble", "apply")))
        for preparation, stages in success_cases:
            for stage in stages:
                with self.subTest(preparation=preparation, stage=stage):
                    run_async(check(stage, preparation))
        refusal_cases: tuple[tuple[bool, CheckpointStage], ...] = (
            (True, "lifecycle"), (True, "time"), (False, "prepare"), (False, "assemble"))
        for preparation, stage in refusal_cases:
            with self.subTest(preparation=preparation, stage=stage, mode="refusal"):
                run_async(check(stage, preparation, "refusal"))
        for mode in ("fault", "durable", "runtime", "cancel"):
            with self.subTest(stage="apply", mode=mode):
                run_async(check("apply", False, mode))


class MixedAtomicOutcomeTests(unittest.TestCase):
    def test_late_time_refusal_and_c2_rollback(self) -> None:
        async def check(c2: bool) -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                value = composition.assembler.assemble(full_request(composition, request))
                assert isinstance(value, TimeLifecyclePatchSet)
                original = composition.time_handler.apply
                async def late(section: TimeAdvanceSection, context: SnapshotApplyContext[TimeLifecycleSection]) -> SectionApplyReceipt | TimeSectionRefused:
                    if not c2:
                        return TimeSectionRefused(category=Outcome.CONFLICT, diagnostics=(TimeCommitRelationIssue(
                            code=TimeCommitIssueCode.STATE_MISMATCH, request=PrepareTimeAdvanceSection(
                                operation_id=context.validation.operation_id, expected_world=context.validation.expected_world,
                                proposal=section.patches[0].proposal), observed=section.patches[0].proposal.interval.end),))
                    receipt = await original(section, context)
                    assert isinstance(receipt, SectionApplyReceipt)
                    return SectionApplyReceipt.model_validate({**receipt.model_dump(), "changed": ()})
                with patch.object(composition.time_handler, "apply", side_effect=late), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes, \
                     patch.object(bundle[4], "append", wraps=bundle[4].append) as metadata:
                    if c2:
                        with self.assertRaises(SnapshotReceiptContractError):
                            await composition.service.apply(value)
                    else:
                        result = await composition.service.apply(value)
                        self.assertIs(result.category, Outcome.CONFLICT)
                        self.assertIsInstance(result.diagnostics[0], TimeCommitRelationIssue)
                    self.assertEqual(writes.await_count, 2)
                    metadata.assert_not_awaited()
                await self.assert_empty(bundle, composition, request)
        for c2 in (False, True):
            with self.subTest(c2=c2):
                run_async(check(c2))

    def test_injected_cas_rolls_back_all_three_sections(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                compare = bundle[2].compare_append
                async def stale(scope: CommitScope, expected: WorldPublicationRef, target: WorldPublicationRef) -> WorldCasResult:
                    wrong = WorldPublicationRef.model_validate({**expected.model_dump(), "publication_id": "stale"})
                    return await compare(scope, wrong, target)
                with patch.object(bundle[2], "compare_append", side_effect=stale), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes, \
                     patch.object(composition.time_store, "append", wraps=composition.time_store.append) as time_write:
                    result, _ = await execute(composition, request)
                    self.assertEqual(writes.await_count, 2)
                    time_write.assert_awaited_once()
                self.assertIs(result.status, InvocationStatus.SUCCEEDED)
                output = TimeLifecycleWriteOutput.model_validate_json(result.terminal_payload()).value
                assert isinstance(output, TimeLifecycleSnapshotApplyResult)
                self.assertIs(output.category, Outcome.CONFLICT)
                await self.assert_empty(bundle, composition, request)
                record = await composition.operations.read("publish")
                assert record is not None
                self.assertEqual(record.terminal, output)
        run_async(check())

    async def assert_empty(self, bundle: SnapshotTestBundle, composition: SqliteTimeLifecycleComposition,
                           request: TimeLifecycleChangesInput) -> None:
        async with bundle[1].read_scope() as scope:
            access = composition.rows.access
            self.assertEqual(await access.all_rows(scope, TimeSnapshotRow,
                "SELECT snapshot_id,payload FROM test_lifecycle_sections"), [])
            self.assertEqual(await access.all_rows(scope, TimeSnapshotRow, "SELECT * FROM time_snapshot_states"), [])
            self.assertEqual(await access.all_rows(scope, TimeSnapshotHistoryRow, "SELECT * FROM time_snapshot_history"), [])
        self.assertEqual(await bundle[2].read("w1"), request.assembly_input.expected_world)

    def test_time_validation_refusal_prevents_every_write(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                wrong = TimePoint(world_uid="w1", timeline_id="t1", seconds=99, nanoseconds=5)
                with patch.object(composition.time_binding, "bind", side_effect=AssertionError("validation wrote Time")), \
                     patch.object(composition.rows, "append", side_effect=AssertionError("validation wrote subject")), \
                     patch.object(composition.time_reader, "read", return_value=TimeCapture(publication=request.time_request.base.publication, point=wrong)):
                    result, _ = await execute(composition, request)
                self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                output = TimeLifecycleWriteOutput.model_validate_json(result.terminal_payload()).value
                assert isinstance(output, TimeLifecycleSnapshotApplyResult)
                self.assertIs(output.category, Outcome.CONFLICT)
                await self.assert_empty(bundle, composition, request)
        run_async(check())

    def test_unknown_commit_and_postcommit_cancel_preserve_durable_result(self) -> None:
        async def check(cancel: bool) -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                commit = bundle[1].driver.commit
                async def lose_ack(conn: GuardedConnection) -> bool:
                    result = await commit(conn)
                    if time_write.await_count:
                        if cancel:
                            return True
                        raise OSError("commit acknowledgement lost")
                    return result
                with patch.object(composition.time_store, "append", wraps=composition.time_store.append) as time_write, \
                     patch.object(bundle[1].driver, "commit", side_effect=lose_ack):
                    result, _ = await execute(composition, request)
                self.assertIs(result.status, InvocationStatus.CANCELLED if cancel else InvocationStatus.FAILED)
                self.assertIsNone(result.terminal)
                async with live_database(bundle[0].path, seed=False) as reopened:
                    fresh = SqliteTimeLifecycleComposition(reopened, reopened[5].writer_claims.access)
                    record = await fresh.operations.read("publish")
                    assert record is not None and isinstance(record.terminal, TimeLifecycleSnapshotApplyResult)
                    self.assertIs(record.terminal.category, Outcome.COMMITTED)
                    value = fresh.assembler.assemble(full_request(fresh, request))
                    assert isinstance(value, TimeLifecyclePatchSet)
                    with patch.object(fresh.time_store, "append", side_effect=AssertionError("replay")), \
                         patch.object(fresh.rows, "append", side_effect=AssertionError("replay")):
                        self.assertEqual(await fresh.service.apply(value), record.terminal)
        for cancel in (False, True):
            with self.subTest(cancel=cancel):
                run_async(check(cancel))

    def test_unknown_rollback_does_not_persist_refusal(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                composition, request = await setup(bundle)
                value = composition.assembler.assemble(full_request(composition, request))
                assert isinstance(value, TimeLifecyclePatchSet)
                with patch.object(composition.time_store, "append", side_effect=RuntimeError("late fault")), \
                     patch.object(bundle[1].driver, "rollback", side_effect=OSError("rollback acknowledgement lost")):
                    with self.assertRaises(UnknownCommitOutcome):
                        await composition.service.apply(value)
                async with live_database(bundle[0].path, seed=False) as reopened:
                    fresh = SqliteTimeLifecycleComposition(reopened, reopened[5].writer_claims.access)
                    record = await fresh.operations.read("publish")
                    assert record is not None
                    self.assertIsNone(record.terminal)
        run_async(check())
