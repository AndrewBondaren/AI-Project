import unittest
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.patch.sections.section import SectionHeader
from unittest.mock import patch
from app.application.patch.encoding.sectionFingerprint import SectionFingerprint
from app.dataModel.patch.sections.dependency import PreparedSectionDependency
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from tests.lifecycle.support import domainSections as d
from tests.lifecycle.support.subjectMock import MockSubjectProducerA
from tests.lifecycle.support.evidenceBuilder import MockLifecycleEvidenceBuilderA
from app.dataModel.lifecycle.storage.acceptedChanges import AcceptedChangesQuery
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from tests.lifecycle.test_sqlite_write_chain import preparation, execute
from tests.lifecycle.support.sqliteComposition import SqliteLifecycleComposition
from tests.lifecycle.support.snapshotContracts import MockSnapshotApplyResult, MockLifecycleSectionRefused
from tests.lifecycle.support.writeChangesContracts import MockWriteChangesOutput
from tests.lifecycle.support import mixedContracts as m
from tests.lifecycle import test_preparation as preparation_helpers
from app.dataModel.lifecycle.operations.kind import LifecycleOperation as Op
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async


class SqliteHistoryTests(unittest.TestCase):
    def test_hundred_creates_share_one_publication_commit(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                inputs = tuple(preparation(composition, base, entity_uid=f"entity-{i}", change_uid=f"change-{i}")
                               for i in range(100))
                produced = MockSubjectProducerA().prepare(d.PrepareMockSubjectA(publication=base, operation_id="publish",
                    batches=(d.MockBatchA(mutations=tuple(mutation for request in inputs
                        for p in request.preparation.subject_section.patches for mutation in p.mutations)),)))
                dependency = PreparedSectionDependency(section_key=produced.section.header.key,
                    section_fingerprint=SectionFingerprint(composition.registry).fingerprint(produced.section))
                changes = tuple(request.preparation.section_request.changes[0] for request in inputs)
                evidence = MockLifecycleEvidenceBuilderA().build(d.BuildMockEvidenceA(section=produced.section,
                    dependency=dependency, links=tuple(d.MockEffectLinkA(change_uid=change.transition.intent.change_uid,
                        effect=effect) for change, effect in zip(changes, produced.admissions[0].effects, strict=True))))
                request = inputs[0].model_copy(update={"preparation": inputs[0].preparation.model_copy(update={
                    "subject_section": produced.section,
                    "section_request": m.PrepareLifecycleSectionAB(operation_id="publish", expected_world=base,
                        changes=changes, domain_evidence=evidence)})})
                committed = []
                commit = bundle[1].driver.commit
                async def track(conn):
                    async with conn.execute("SELECT COUNT(*) FROM test_lifecycle_sections") as cursor:
                        count = (await cursor.fetchone())[0]
                    if count:
                        committed.append(count)
                    return await commit(conn)
                with patch.object(bundle[1].driver, "commit", side_effect=track):
                    result, _ = await execute(composition, request)
                outcome = MockWriteChangesOutput.model_validate_json(result.terminal).value
                self.assertIs(outcome.category, SnapshotApplyOutcomeKind.COMMITTED)
                self.assertEqual(committed, [2])
                async with bundle[1].read_scope() as scope:
                    payloads = await composition.rows.read(outcome.committed.publication, scope)
                lifecycle = m.LifecycleSectionAB.model_validate_json(next(p for p in payloads if '"mock.lifecycle"' in p))
                self.assertEqual([p.header.ref.ordinal for p in lifecycle.patches], list(range(100)))
                self.assertEqual([p.prepared.transition.intent.change_uid for p in lifecycle.patches],
                                 [f"change-{i}" for i in range(100)])
                q1 = outcome.committed.publication
                await composition.prepare_operation("replace")
                old_states = tuple(p.prepared.transition.participants[0].after for p in lifecycle.patches[:50])
                predecessors = tuple(s.entity for s in old_states)
                successors = tuple(m.RefA(kind="test_entity_a", entity_uid=f"successor-{i}") for i in range(50))
                produced = MockSubjectProducerA().prepare(d.PrepareMockSubjectA(publication=q1, operation_id="replace",
                    batches=(d.MockBatchA(mutations=tuple(d.MockMutationA(entity=entity, slot=slot,
                        before=True if ending else None, after=not ending, action_uid="action")
                        for entities, ending in ((predecessors, True), (successors, False))
                        for entity in entities for slot in ("primary", "index"))),)))
                template = preparation_helpers.request_for(Op.REPLACEMENT, "A")
                ready = m.ReplaceRequestA(intent=m.ReplaceIntentA(change_uid="replace-100", reason=template.intent.reason,
                    predecessors=predecessors, successors=successors),
                    capture=m.CaptureA(publication=q1, entities=tuple(m.PresentA(state=s) for s in old_states)
                        + tuple(m.AbsentA(entity=e) for e in successors), last_transitions=()), admission=produced.admissions[0])
                replacement = preparation_helpers.PreparationTests().pipeline(Op.REPLACEMENT, "A").prepare_replacement(ready)
                dependency = PreparedSectionDependency(section_key=produced.section.header.key,
                    section_fingerprint=SectionFingerprint(composition.registry).fingerprint(produced.section))
                evidence = MockLifecycleEvidenceBuilderA().build(d.BuildMockEvidenceA(section=produced.section,
                    dependency=dependency, links=tuple(d.MockEffectLinkA(change_uid="replace-100", effect=e)
                        for e in produced.admissions[0].effects)))
                next_input = preparation(composition, q1, operation_id="replace", turn_id=2)
                next_input = next_input.model_copy(update={"preparation": next_input.preparation.model_copy(update={
                    "subject_section": produced.section, "section_request": m.PrepareLifecycleSectionAB(
                        operation_id="replace", expected_world=q1, changes=(replacement,), domain_evidence=evidence)})})
                committed.clear()
                with patch.object(bundle[1].driver, "commit", side_effect=track):
                    result, _ = await execute(composition, next_input)
                outcome = MockWriteChangesOutput.model_validate_json(result.terminal).value
                self.assertIs(outcome.category, SnapshotApplyOutcomeKind.COMMITTED)
                # The claim transaction still observes the two prior rows;
                # only the publication transaction adds the two new sections.
                self.assertEqual(committed, [2, 4])
                async with bundle[1].read_scope() as scope:
                    payloads = await composition.rows.read(outcome.committed.publication, scope)
                replacements = [m.LifecycleSectionAB.model_validate_json(p) for p in payloads if '"mock.lifecycle"' in p]
                self.assertEqual(len(replacements[-1].patches), 1)
                transition = replacements[-1].patches[0].prepared.transition
                self.assertEqual(tuple(p.after.entity for p in transition.participants), predecessors + successors)
                self.assertEqual(len(transition.participants), 100)
        run_async(check())

    def test_two_publications_preserve_history_and_retry_identity(self):
        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                composition = SqliteLifecycleComposition(bundle, bundle[2]._access)
                await composition.prepare_operation()
                first = preparation(composition, base)
                result, _ = await execute(composition, first)
                outcome = MockWriteChangesOutput.model_validate_json(result.terminal).value
                self.assertIsInstance(outcome, MockSnapshotApplyResult)
                q1 = outcome.committed.publication
                await composition.prepare_operation("second")
                second = preparation(composition, q1, operation_id="second", entity_uid="entity-b",
                                     change_uid="create-b", turn_id=2)
                result, _ = await execute(composition, second)
                q2 = MockWriteChangesOutput.model_validate_json(result.terminal).value.committed.publication
                original = first.preparation.section_request.changes[0]
                ref = original.transition.participants[0].after.last_transition
                async with bundle[1].read_scope() as scope:
                    accepted = await composition.lifecycle.lookup_accepted_changes(
                        AcceptedChangesQuery(publication=q2, refs=(ref,)), scope=scope)
                    self.assertEqual(accepted.entries[0].transition, original.transition)
                    self.assertEqual(len(await composition.rows.read(q2, scope)), 4)
                # A third publication operation borrows a real transaction; equal
                # Lifecycle retry is independent of subject idempotence.
                retry = original.model_copy(update={"base": q2})
                # This assertion exercises the storage port, not evidence admission.
                native_patch = m.CreatePatchA(header=PatchHeader(
                    ref=PatchRef(
                        operation_id="retry", section_key="mock.lifecycle", ordinal=0), format_version=1, depends_on=(), artifacts=()), prepared=retry)
                native = m.LifecycleSectionAB(header=SectionHeader(key="mock.lifecycle", format_version=2, depends_on=()),
                    patches=(native_patch,), domain_evidence=())
                target = WorldSnapshotRef(world_uid=q2.world_uid, timeline_id=q2.active_timeline_id, snapshot_id="unused")
                async with bundle[1].transaction("retry") as scope:
                    appended = await composition.lifecycle.bind(scope).append(native, expected=q2, target=target)
                    self.assertEqual((appended.changed, appended.state, appended.history), ((), None, None))
                    changed = retry.model_copy(update={"transition": retry.transition.model_copy(update={"intent":
                        retry.transition.intent.model_copy(update={"reason": retry.transition.intent.reason.model_copy(update={"action_uid": "different"})})})})
                    refused = await composition.lifecycle.bind(scope).append(native.model_copy(update={
                        "patches": (native_patch.model_copy(update={"prepared": changed}),)}), expected=q2, target=target)
                    self.assertIsInstance(refused, MockLifecycleSectionRefused)
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(len(await composition.rows.read(q2, scope)), 4)
                for operation, changed_reason in (("equal-publication", False), ("conflict-publication", True)):
                    await composition.prepare_operation(operation)
                    request = preparation(composition, q2, operation_id=operation, turn_id=3,
                        entity_uid="different-entity" if changed_reason else "entity-a")
                    with patch.object(composition.rows, "append", wraps=composition.rows.append) as writes:
                        result, _ = await execute(composition, request)
                        writes.assert_not_awaited()
                    outcome = MockWriteChangesOutput.model_validate_json(result.terminal).value
                    self.assertIs(outcome.category, SnapshotApplyOutcomeKind.CONFLICT)
                    codes = {str(i.code) for i in outcome.diagnostics}
                    self.assertEqual("subject_before_mismatch" in codes, not changed_reason)
                    self.assertEqual("change_payload_conflict" in codes, changed_reason)
                    self.assertEqual(await bundle[2].read("w1"), q2)
        run_async(check())
