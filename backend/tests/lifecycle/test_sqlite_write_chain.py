"""Variant A through real CALL/executor, assembler and shared SQLite publication."""
import asyncio
import unittest
from unittest.mock import patch
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.graphs.graphCompiler import GraphCompiler
from app.application.engine.runtime.dag.dagExecutor import DAGExecutor
from app.application.engine.runtime.execution.nodeRunner import NodeRunner
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.application.engine.runtime.validation.nodeValidator import NodeValidator
from app.application.engine.runtime.invocations.memoryExecutionStore import MemoryExecutionStore
from app.application.lifecycle.changes.createPipelineOpenPipeline import LifecycleCreatePipelineOpenPipeline
from app.application.lifecycle.contracts.preparationBinding import LifecyclePreparationBinding
from app.application.lifecycle.publication.sectionPipelineOpenPipeline import LifecycleSectionPipelineOpenPipeline
from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.application.patch.encoding.sectionFingerprint import SectionFingerprint
from app.dataModel.engine.dag.identity import ExecutionId, PlanRevision
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationStatus
from app.dataModel.lifecycle.operations.kind import LifecycleOperation
from app.dataModel.lifecycle.results.errors import LifecycleSectionRefused
from app.dataModel.patch.sections.dependency import PreparedSectionDependency
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from tests.dag_typing.fixtures import GraphBindings, GraphRuleState
from tests.lifecycle.support import mixedContracts as m, domainSections as d
from tests.lifecycle.support.subjectMock import MockSubjectProducerA
from tests.lifecycle.support.evidenceBuilder import MockLifecycleEvidenceBuilderA
from tests.lifecycle.support.sqliteComposition import SqliteLifecycleComposition
from tests.lifecycle.support.snapshotContracts import MockAssemblyInput, MockPatchSet, MockSnapshotApplyResult
from tests.lifecycle.support.writeChangesContracts import MockPrepareChangesInput, MockWriteChangesInput, MockWriteChangesOutput
from tests.lifecycle.support.nodeContracts import SECTIONAB_CONTRACT, SectionNodeInputAB
from tests.lifecycle.support.nodes.lifecycle.sectionABNode import SectionABNode
from tests.lifecycle.support.nodes.patchSet.assemblePatchSetNode import AssemblePatchSetNode
from tests.lifecycle.support.nodes.snapshot.applySnapshotNode import ApplySnapshotNode
from tests.lifecycle.support.nodes.writeChanges.prepareChangesNode import PrepareChangesNode
from tests.lifecycle.support.nodes.writeChanges.writeChangesNode import WriteChangesNode
from tests.lifecycle.support.nodes.writeChanges.registration import register_mock_write_orchestrators
from tests.lifecycle.support.writeNodeBindings import register_mock_write_leaves
from tests.lifecycle.test_preparation import policy
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async


def preparation(composition, base, *, missing_evidence=False, operation_id="publish", entity_uid="entity-a", change_uid="create-a", turn_id=1):
    entity = m.RefA(kind="test_entity_a", entity_uid=entity_uid)
    produced = MockSubjectProducerA().prepare(d.PrepareMockSubjectA(publication=base, operation_id=operation_id,
        batches=(d.MockBatchA(mutations=tuple(d.MockMutationA(entity=entity, slot=slot, before=None,
            after=True, action_uid="action") for slot in ("primary", "index"))),)))
    assert isinstance(produced, d.PreparedMockSubjectA)
    request = m.CreateRequestA(intent=m.CreateIntentA(entity=entity, change_uid=change_uid,
        reason=m.TestAReason(reason_id="test_a_action", action_uid="action", operation=LifecycleOperation.CREATE)),
        capture=m.CaptureA(publication=base, entities=(m.AbsentA(entity=entity),), last_transitions=()),
        admission=produced.admissions[0])
    change = LifecycleCreatePipelineOpenPipeline(binding=LifecyclePreparationBinding(m.CreateRequestA, m.CreateA),
        policy=policy()).prepare_create(request)
    assert isinstance(change, m.CreateA)
    evidence = MockLifecycleEvidenceBuilderA().build(d.BuildMockEvidenceA(section=produced.section,
        dependency=PreparedSectionDependency(section_key=produced.section.header.key,
            section_fingerprint=SectionFingerprint(composition.registry).fingerprint(produced.section)),
        links=tuple(d.MockEffectLinkA(change_uid=change_uid, effect=effect) for effect in produced.admissions[0].effects)))
    assert not isinstance(evidence, LifecycleSectionRefused)
    return MockWriteChangesInput(preparation=MockPrepareChangesInput(
        section_request=m.PrepareLifecycleSectionAB(operation_id=operation_id, expected_world=base,
            changes=(change,), domain_evidence=() if missing_evidence else evidence),
        subject_section=produced.section,
        assembly_input=MockAssemblyInput(format_version=1, operation_id=operation_id,
            preparation_fingerprint="c" * 64, world_uid=base.world_uid, timeline_id=base.active_timeline_id,
            turn_id=turn_id, expected_world=base, expected_players=(), sections=())))


async def execute(composition, request):
    registry, bindings = NodeRegistry(), GraphBindings()
    registry.register_python(SectionABNode, PythonNodeExecutor, SECTIONAB_CONTRACT)
    register_mock_write_leaves(registry)
    register_mock_write_orchestrators(registry)
    nodes = (WriteChangesNode(), PrepareChangesNode(),
        SectionABNode(ready_input=SectionNodeInputAB(request=request.preparation.section_request),
            pipeline=LifecycleSectionPipelineOpenPipeline(binding=composition.lifecycle_binding)),
        AssemblePatchSetNode(assembler=PatchSetAssembler(MockAssemblyInput, MockPatchSet)),
        ApplySnapshotNode(snapshot=composition.service))
    bindings.nodes.update({node.id: node for node in nodes})
    compiler = GraphCompiler(registry, bindings, compile_rules=lambda rules: (), evaluate_rules=lambda *_: True)
    compiler.precompile()
    plan = compiler.compile(GraphRuleState(), invocation_root=WriteChangesNode.id)
    executor = DAGExecutor(NodeRunner(ContractValidator(), NodeValidator()), {PythonNodeExecutor: PythonNodeExecutor()})
    store, key = MemoryExecutionStore(), ExecutionId("sqlite-lifecycle")
    result = await asyncio.wait_for(executor.run_invocation(plan, key, WriteChangesNode.id,
        PlanRevision("1"), store, owner="test", workers=1, invocation_limit=10, input=request), timeout=30)
    graph = InvocationGraph.model_validate_json((await store.load(key)).blob)
    return result, graph


class SqliteWriteChainTests(unittest.TestCase):
    def test_actual_commit_and_reopened_terminal_replay(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                request = preparation(composition, base)
                result, graph = await execute(composition, request)
                self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                output = MockWriteChangesOutput.model_validate_json(result.terminal)
                self.assertIsInstance(output.value, MockSnapshotApplyResult)
                self.assertIs(output.value.category, Outcome.COMMITTED)
                self.assertEqual(len(graph.records), 5)
                async with bundle[1].read_scope() as scope:
                    payloads = await composition.rows.read(output.value.committed.publication, scope)
                self.assertEqual(len(payloads), 2)
                lifecycle = m.LifecycleSectionAB.model_validate_json(next(p for p in payloads if '"mock.lifecycle"' in p))
                self.assertTrue(lifecycle.patches[0].prepared.transition.participants[0].after.active)
                subject = d.TestDomainSectionA.model_validate_json(next(p for p in payloads if '"mock.lifecycle"' not in p))
                self.assertTrue(all(mutation.after for p in subject.patches for mutation in p.mutations))
                async with live_database(bundle[0].path, seed=False) as reopened:
                    fresh = SqliteLifecycleComposition(reopened, reopened[2]._access)
                    with patch.object(fresh.subject, "apply", side_effect=AssertionError("replay subject")), \
                         patch.object(fresh.lifecycle, "bind", side_effect=AssertionError("replay Lifecycle")), \
                         patch.object(fresh.rows, "append", side_effect=AssertionError("replay write")):
                        replay, _ = await execute(fresh, request)
                    self.assertIs(replay.status, InvocationStatus.SUCCEEDED, replay.diagnostics)
                    self.assertEqual(MockWriteChangesOutput.model_validate_json(replay.terminal), output)
        run_async(check())

    def test_section_refusal_has_no_dependent_call_or_writes(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                result, graph = await execute(composition, preparation(composition, base, missing_evidence=True))
                self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                self.assertIsInstance(MockWriteChangesOutput.model_validate_json(result.terminal).value, LifecycleSectionRefused)
                self.assertEqual(len(graph.records), 3)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await composition.rows.access.all(scope, "SELECT * FROM test_lifecycle_sections"), [])
                self.assertEqual(await bundle[2].read("w1"), base)
        run_async(check())

    def test_failure_after_subject_write_rolls_back_both(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                with patch.object(composition.lifecycle, "bind", side_effect=RuntimeError("after subject write")), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes:
                    result, _ = await execute(composition, preparation(composition, base))
                    self.assertEqual(writes.await_count, 1)
                self.assertIs(result.status, InvocationStatus.FAILED)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await composition.rows.access.all(scope, "SELECT * FROM test_lifecycle_sections"), [])
                self.assertEqual(await bundle[2].read("w1"), base)
                record = await composition.operations.read("publish")
                self.assertIsNone(record.terminal)
        run_async(check())

    def test_cas_conflict_rolls_back_both_written_sections(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                compare = bundle[2].compare_append
                async def stale(scope, expected, target):
                    wrong = WorldPublicationRef(world_uid=expected.world_uid, publication_id="stale",
                        pack_hash=expected.pack_hash, snapshot_head=expected.snapshot_head,
                        active_timeline_id=expected.active_timeline_id, gameplay_started=expected.gameplay_started)
                    return await compare(scope, wrong, target)
                with patch.object(bundle[2], "compare_append", side_effect=stale), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes:
                    result, _ = await execute(composition, preparation(composition, base))
                    self.assertEqual(writes.await_count, 2)
                self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                outcome = MockWriteChangesOutput.model_validate_json(result.terminal).value
                self.assertIsInstance(outcome, MockSnapshotApplyResult)
                self.assertIs(outcome.category, Outcome.CONFLICT)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await composition.rows.access.all(scope, "SELECT * FROM test_lifecycle_sections"), [])
                self.assertEqual(await bundle[2].read("w1"), base)
                self.assertEqual((await composition.operations.read("publish")).terminal, outcome)
        run_async(check())

    def test_stale_publication_conflicts_before_domain_and_metadata_writes(self):
        from tests.snapshotCore.support.fixtures import live_tick
        from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode

        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                request = preparation(composition, base)
                _, competing = await live_tick(bundle, "competitor")
                with patch.object(composition.rows, "append", wraps=composition.rows.append) as writes, \
                     patch.object(bundle[4], "append", wraps=bundle[4].append) as metadata, \
                     patch.object(bundle[2], "compare_append", wraps=bundle[2].compare_append) as cas:
                    result, _ = await execute(composition, request)
                    writes.assert_not_awaited()
                    metadata.assert_not_awaited()
                    cas.assert_not_awaited()
                self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                outcome = MockWriteChangesOutput.model_validate_json(result.terminal).value
                self.assertIs(outcome.category, Outcome.CONFLICT)
                self.assertEqual(tuple(i.code for i in outcome.diagnostics),
                                 (SnapshotApplyCode.WORLD_EXPECTATION_MISMATCH,))
                self.assertEqual(await bundle[2].read("w1"), competing.committed.publication)
                self.assertEqual((await bundle[5].read("competitor")).terminal, competing)
                self.assertEqual((await composition.operations.read("publish")).terminal, outcome)
        run_async(check())

    def test_inconsistent_read_injection_rolls_back_on_metadata_fault(self):
        from tests.snapshotCore.support.fixtures import live_tick
        from app.dataModel.worldSnapshot.results.publication import WorldCasMismatch

        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                request = preparation(composition, base)
                _, competing = await live_tick(bundle, "competitor")
                head = competing.committed.publication
                self.assertNotEqual(head, base)
                assign = composition.service._expected.assign
                compare = bundle[2].compare_append
                append_metadata = bundle[4].append
                metadata_errors = []

                async def capture_metadata_error(*args, **kwargs):
                    try:
                        return await append_metadata(*args, **kwargs)
                    except Exception as error:
                        metadata_errors.append(str(error))
                        raise

                async def pinned(request, *, scope, metadata_reader):
                    # Inject an inconsistent read, impossible in the normal
                    # BEGIN IMMEDIATE + expected-check sequence.
                    with patch.object(bundle[2], "read", return_value=base):
                        return await assign(request, scope=scope, metadata_reader=metadata_reader)

                with patch.object(composition.service._expected, "assign", side_effect=pinned), \
                     patch.object(bundle[2], "compare_append", wraps=compare) as cas, \
                     patch.object(bundle[4], "append", side_effect=capture_metadata_error), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes:
                    result, _ = await execute(composition, request)
                    self.assertEqual(writes.await_count, 2)
                    cas.assert_not_awaited()
                # Existing UNIQUE(timeline_id, turn_id) rejects metadata before
                # CAS. This is rollback evidence, not a typed CAS-chain PASS.
                self.assertIs(result.status, InvocationStatus.FAILED)
                self.assertEqual(len(metadata_errors), 1)
                self.assertEqual(metadata_errors[0], "snapshot tick already exists")
                self.assertEqual(await bundle[2].read("w1"), head)
                self.assertEqual((await bundle[5].read("competitor")).terminal, competing)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await composition.rows.access.all(scope,
                        "SELECT * FROM test_lifecycle_sections"), [])
                async with bundle[1].transaction("publish") as scope:
                    mismatch = await compare(scope, base, head)
                    self.assertIsInstance(mismatch, WorldCasMismatch)
                    self.assertEqual(mismatch.expected, base)
                    self.assertEqual(mismatch.observed, head)
                self.assertEqual(await bundle[2].read("w1"), head)
        run_async(check())

    def test_lifecycle_validation_conflict_prevents_all_writes(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                request = preparation(composition, base)
                after = request.preparation.section_request.changes[0].transition.participants[0].after
                capture = m.CaptureA(publication=base, entities=(m.PresentA(state=after),), last_transitions=())
                with patch.object(composition.lifecycle, "read_for_section", return_value=(capture,)), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes:
                    result, _ = await execute(composition, request)
                    writes.assert_not_awaited()
                self.assertIs(result.status, InvocationStatus.SUCCEEDED, result.diagnostics)
                outcome = MockWriteChangesOutput.model_validate_json(result.terminal).value
                self.assertIsInstance(outcome, MockSnapshotApplyResult)
                self.assertIs(outcome.category, Outcome.CONFLICT)
                self.assertEqual(await bundle[2].read("w1"), base)
        run_async(check())

    def test_cancellation_after_subject_write_rolls_back(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                with patch.object(composition.lifecycle, "bind", side_effect=asyncio.CancelledError()), \
                     patch.object(composition.rows, "append", wraps=composition.rows.append) as writes:
                    result, _ = await execute(composition, preparation(composition, base))
                    self.assertEqual(writes.await_count, 1)
                self.assertIs(result.status, InvocationStatus.CANCELLED)
                self.assertIsNone(result.terminal)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await composition.rows.access.all(scope, "SELECT * FROM test_lifecycle_sections"), [])
                self.assertIsNone((await composition.operations.read("publish")).terminal)
        run_async(check())

    def test_lost_commit_ack_and_cancellation_never_return_false_terminal(self):
        async def check(cancel):
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                request = preparation(composition, base)
                commit, append = bundle[1].driver.commit, composition.rows.append
                wrote = False
                async def append_and_mark(section, target, scope):
                    nonlocal wrote
                    await append(section, target, scope)
                    wrote = True
                async def commit_without_ack(conn):
                    cancelled = await commit(conn)
                    if wrote:
                        if cancel:
                            return True
                        raise OSError("commit acknowledgement lost")
                    return cancelled
                with patch.object(composition.rows, "append", side_effect=append_and_mark), \
                     patch.object(bundle[1].driver, "commit", side_effect=commit_without_ack):
                    result, _ = await execute(composition, request)
                self.assertIs(result.status, InvocationStatus.CANCELLED if cancel else InvocationStatus.FAILED)
                self.assertIsNone(result.terminal)
                async with live_database(bundle[0].path, seed=False) as reopened:
                    fresh = SqliteLifecycleComposition(reopened, reopened[2]._access)
                    terminal = (await fresh.operations.read("publish")).terminal
                    self.assertIsInstance(terminal, MockSnapshotApplyResult)
                    self.assertIs(terminal.category, Outcome.COMMITTED)
                    async with reopened[1].read_scope() as scope:
                        self.assertEqual(len(await fresh.rows.read(terminal.committed.publication, scope)), 2)
        for cancel in (False, True):
            with self.subTest(cancel=cancel):
                run_async(check(cancel))
