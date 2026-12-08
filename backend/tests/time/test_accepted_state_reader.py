"""Required clock reads through real SQLite and a borrowed publication scope."""

import unittest

from app.application.publication.errors import PublicationInfrastructureError
from app.application.time.integration.errors import TimeCommitInfrastructureError, TimeStoredStateError
from app.application.time.storage.acceptedStateReader import TimeAcceptedStateReader
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.results.commit import TimeCommitFaultCode as Code
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.dataModel.time.storage.state import CLOCK_SECTION, PublicationTimeState, StoredTimeState, TimeClockState
from app.dataModel.time.values.point import TimePoint
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.reads.sectionSource import InitialSectionSource, SnapshotSectionSource
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef
from app.db.models.timeStates import TimePublicationRow, TimeSnapshotRow
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.timeStateReader import SqliteTimeStateReader
from tests.snapshotCore.storage.publication.test_accepted_state_reader import publish
from tests.snapshotCore.storage.publication.test_history import OTHER, receipt
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async


class AcceptedClockTests(unittest.TestCase):
    def test_initial_exact_query_and_closed_scope(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                access = ScopedSqliteAccess(bundle[1].registry)
                reader = TimeAcceptedStateReader(SqliteTimeStateReader(access))
                source = InitialSectionSource(query_publication=initial, source_publication=initial,
                    section_key=CLOCK_SECTION)
                request = TimeAcceptedStateRead(publication=initial, source=source)
                point = TimePoint(world_uid="w1", timeline_id="t1", seconds=-1, nanoseconds=999999999)
                state = PublicationTimeState(publication=initial, state=TimeClockState(point=point))
                async with bundle[1].transaction("fixture") as scope:
                    with self.assertRaises(TimeCommitInfrastructureError) as missing:
                        await reader.read(request, scope.read_scope)
                    self.assertEqual(missing.exception.issues[0].code, Code.REQUIRED_STATE_MISSING)
                    await access.insert(scope, TimePublicationRow(initial.publication_id, state.model_dump_json()))
                    self.assertEqual(await reader.read(request, scope.read_scope), TimeCapture(publication=initial, point=point))
                    other = WorldPublicationRef(world_uid=initial.world_uid, publication_id="other",
                        pack_hash=initial.pack_hash, snapshot_head=None, active_timeline_id="t1", gameplay_started=True)
                    with self.assertRaises(TimeCommitInfrastructureError) as mismatch:
                        await reader.read(TimeAcceptedStateRead(publication=other, source=source), scope.read_scope)
                    self.assertEqual(mismatch.exception.issues[0].code, Code.SOURCE_BINDING_MISMATCH)
                    borrowed = scope.read_scope
                with self.assertRaises(PublicationInfrastructureError) as closed:
                    await reader.read(request, borrowed)
                self.assertNotIsInstance(closed.exception, TimeCommitInfrastructureError)
        run_async(check())

    def test_inherited_source_is_not_replaced_with_head(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                snapshot = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="clock")
                ref = SectionStateRef(snapshot=snapshot, section_key=CLOCK_SECTION, format_version=1)
                current = await publish(bundle, initial, "op", snapshot, ref,
                    (receipt(key=CLOCK_SECTION, states=(ref,)),))
                child = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="child")
                inherited = await publish(bundle, current, "second", child, ref, ())
                access = ScopedSqliteAccess(bundle[1].registry)
                reader = TimeAcceptedStateReader(SqliteTimeStateReader(access))
                point = TimePoint(world_uid="w1", timeline_id="t1", seconds=42, nanoseconds=7)
                state = StoredTimeState(ref=ref, state=TimeClockState(point=point))
                async with bundle[1].transaction("fixture") as scope:
                    await access.insert(scope, TimeSnapshotRow(snapshot.snapshot_id, state.model_dump_json()))
                    source = SnapshotSectionSource(query_publication=inherited, state_ref=ref)
                    self.assertNotEqual(source.state_ref.snapshot, inherited.snapshot_head)
                    result = await reader.read(TimeAcceptedStateRead(publication=inherited, source=source), scope.read_scope)
                    self.assertEqual(result, TimeCapture(publication=inherited, point=point))
                    unsupported = SnapshotSectionSource(query_publication=inherited,
                        state_ref=SectionStateRef(snapshot=snapshot, section_key=OTHER, format_version=2))
                    with self.assertRaises(TimeCommitInfrastructureError) as caught:
                        await reader.read(TimeAcceptedStateRead(publication=inherited, source=unsupported), scope.read_scope)
                    self.assertEqual(tuple(issue.code for issue in caught.exception.issues),
                        (Code.SOURCE_BINDING_MISMATCH, Code.UNSUPPORTED_STATE_VERSION))
        run_async(check())

    def test_corruption_and_valid_foreign_identity_are_distinct(self):
        async def check():
            async with live_database() as bundle:
                db, commits, *_ = bundle
                initial = await live_started(bundle)
                point = TimePoint(world_uid="w1", timeline_id="t1", seconds=3, nanoseconds=4)
                state = PublicationTimeState(publication=initial, state=TimeClockState(point=point))
                valid = state.model_dump_json()
                foreign = WorldPublicationRef(world_uid=initial.world_uid, publication_id="foreign",
                    pack_hash=initial.pack_hash, snapshot_head=None, active_timeline_id="t1", gameplay_started=True)
                other = PublicationTimeState(publication=foreign, state=TimeClockState(point=point)).model_dump_json()
                access = ScopedSqliteAccess(commits.registry)
                reader = TimeAcceptedStateReader(SqliteTimeStateReader(access))
                request = TimeAcceptedStateRead(publication=initial, source=InitialSectionSource(
                    query_publication=initial, source_publication=initial, section_key=CLOCK_SECTION))
                async with commits.transaction("fixture") as scope:
                    await access.insert(scope, TimePublicationRow(initial.publication_id, valid))
                # Deliberate persisted corruption, outside the production append path.
                async with db.transaction():
                    await db.conn.execute("DROP TRIGGER time_publication_states_no_update")
                malformed = ("{", valid.replace('"seconds":3', '"seconds":3,"seconds":3'),
                    valid.replace('"seconds":3', '"seconds":NaN'),
                    valid.replace('"seconds":3', '"seconds":3.0'),
                    valid.replace('"seconds":3', '"seconds":"3"'),
                    valid[:-1] + ',"version":2}')
                for payload, expected in ((*((item, Code.STORED_STATE_CORRUPT) for item in malformed),
                                           (other, Code.SOURCE_BINDING_MISMATCH))):
                    async with db.transaction():
                        await db.conn.execute("UPDATE time_publication_states SET payload=? WHERE publication_id=?",
                            (payload, initial.publication_id))
                    async with commits.transaction("read") as scope:
                        with self.assertRaises(TimeCommitInfrastructureError) as caught:
                            await reader.read(request, scope.read_scope)
                    self.assertEqual(caught.exception.issues[0].code, expected)
                    self.assertIsInstance(caught.exception.__cause__, TimeStoredStateError)
                    if expected is Code.STORED_STATE_CORRUPT:
                        self.assertIsInstance(caught.exception.__cause__.__cause__, ValueError)
        run_async(check())
