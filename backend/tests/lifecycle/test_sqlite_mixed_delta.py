"""Storage boundary regression; JSON transport is mocked, writer/readers are real."""
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock
from tests.lifecycle.test_apply_predicates import native_and_reads
from tests.lifecycle.test_participant import MockCommitScope
from tests.lifecycle.support.sqliteParticipants import SqliteMockLifecycle, SqliteMockLifecycleWriter
from tests.lifecycle.support import mixedContracts as m
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.lifecycle.operations.kind import LifecycleOperation as Op
from app.dataModel.patch.changes.header import PatchHeader, PatchRef


class MixedDeltaTests(IsolatedAsyncioTestCase):
    async def test_mixed_retry_after_end_preserves_current_and_history(self):
        native, _, _, base = native_and_reads()
        scope = MockCommitScope()
        payloads = []
        rows = Mock()
        rows.read = AsyncMock(side_effect=lambda *args: tuple(payloads))
        async def save(section, target, scope):
            payloads.append(section.model_dump_json())
        rows.append = AsyncMock(side_effect=save)
        owner = SqliteMockLifecycle(rows)
        writer = SqliteMockLifecycleWriter(owner, scope)
        target = WorldSnapshotRef(world_uid=base.world_uid,
            timeline_id=base.active_timeline_id, snapshot_id="target")
        def section(patches):
            return m.LifecycleSectionAB(header=native.header, patches=patches,
                                       domain_evidence=native.domain_evidence)
        create, new = native.patches[:2]
        await writer.append(section((create,)), expected=base, target=target)
        state = create.prepared.transition.participants[0].after
        ref = type(state.last_transition)(world_uid=base.world_uid,
            origin_timeline_id=base.active_timeline_id, change_uid="end-original")
        ended = m.EntityStateA(entity=state.entity, active=False, last_transition=ref)
        intent = m.EndIntentA(entity=state.entity, change_uid=ref.change_uid,
            reason=m.TestAReason(reason_id="test_a_action", action_uid="end", operation=Op.END))
        ending = m.EndPatchA(header=PatchHeader(ref=PatchRef(operation_id="ending",
            section_key=native.header.key, ordinal=0), format_version=1, depends_on=(), artifacts=()),
            prepared=m.EndA(base=base, transition=m.EndTransitionA(intent=intent,
                participants=(m.ParticipantA(before=m.PresentA(state=state), after=ended),))))
        await writer.append(section((ending,)), expected=base, target=target)
        result = await writer.append(section((create, new)), expected=base, target=target)
        self.assertEqual(result.changed, (new.header.ref,))
        persisted = m.LifecycleSectionAB.model_validate_json(payloads[-1])
        self.assertEqual(persisted.patches, (new,))
        self.assertEqual(persisted.header, native.header)
        self.assertEqual(persisted.domain_evidence, native.domain_evidence)
        reader = await owner.participant(base, scope.read_scope, writer=scope)
        captures = await reader.read_for_section(section((create, new)), publication=base,
                                                 scope=scope.read_scope)
        observed = [fact.state for capture in captures for fact in capture.entities]
        self.assertIn(ended, observed)
        self.assertNotIn(state, observed)
        before = len(payloads)
        retry = await writer.append(section((create, new)), expected=base, target=target)
        self.assertEqual(retry.changed, ())
        self.assertEqual(len(payloads), before)
