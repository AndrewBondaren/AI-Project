"""Real SQLite expected-context admission, allocation and parent-read reuse."""
import unittest
from unittest.mock import patch
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.service.attemptContextBuilder import SnapshotAttemptContextBuilder
from app.application.worldSnapshot.service.snapshotAttemptErrors import _SnapshotValidationRefused
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from app.application.worldSnapshot.service.snapshotPinnedBaseReader import SnapshotPinnedBaseReader
from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation
from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode
from app.db.repositories.sqlite.snapshotCore.expectedContext import SqliteSnapshotExpectedContext
from tests.snapshotCore.support.fakeSection import FakePatchSet, FakeSectionRefused
from tests.snapshotCore.support.fixtures import live_database, live_started, live_tick, run_async


def request(expected, *, turn=1, players=(), timeline="t1"):
    return FakePatchSet(format_version=1, operation_id="candidate", world_uid="w1",
        preparation_fingerprint="a" * 64, timeline_id=timeline, turn_id=turn,
        expected_world=expected, expected_players=players, sections=())


class ExpectedContextTests(unittest.TestCase):
    def test_first_tick_allocates_without_history_read_or_writes(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, players, history, _ = bundle
                expected = await live_started(bundle)
                guard = SqliteSnapshotExpectedContext(world, players, history)
                heads = (PlayerHeadExpectation(player_uid="p1", expected_head=None),)
                with patch.object(history, "read", wraps=history.read) as read:
                    async with commits.transaction("candidate") as scope:
                        target = await guard.assign(request(expected, players=heads), scope=scope.read_scope)
                        self.assertEqual(target.world_snapshot.timeline_id, "t1")
                        self.assertEqual(tuple(ref.player_uid for ref in target.player_snapshots), ("p1",))
                        self.assertNotEqual(target.world_snapshot.snapshot_id, target.player_snapshots[0].snapshot_id)
                        self.assertEqual(dict(target.bases), {})
                    self.assertEqual(read.await_count, 0)
                self.assertEqual(await world.read("w1"), expected)
                self.assertIsNone(await players.read("p1"))
        run_async(check())

    def test_next_turn_reuses_parent_and_reads_remaining_player_after_guard(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, players, history, _ = bundle
                await live_started(bundle)
                await live_tick(bundle)
                expected = await world.read("w1")
                player = await players.read("p1")
                candidate = request(expected, turn=2,
                    players=(PlayerHeadExpectation(player_uid="p1", expected_head=player),))
                with patch.object(history, "read", wraps=history.read) as read:
                    async with commits.transaction("candidate") as scope:
                        reader = SnapshotAttemptMetadataReader(history, scope.read_scope)
                        await SqliteSnapshotExpectedContext(world, players, history).assign(
                            candidate, scope=scope.read_scope, metadata_reader=reader)
                        self.assertEqual(read.await_count, 1)
                        context = SnapshotAttemptContextBuilder(registry=SectionRegistry(FakeSectionRefused)).build(
                            candidate, scope=scope.read_scope, resolved_dependencies=())
                        bases = await SnapshotPinnedBaseReader.load(context, reader=reader)
                        # The player adapter independently validates its world row.
                        # The base reader itself reuses the guard's world envelope.
                        self.assertEqual(read.await_count, 3)
                        self.assertEqual(tuple(bases), (expected.snapshot_head, player))
                        self.assertEqual(read.await_args_list[0].args, (expected.snapshot_head,))
                        self.assertEqual(read.await_args_list[1].args, (player,))
                        self.assertEqual(read.await_args_list[2].args, (expected.snapshot_head,))
                        read.reset_mock()
                        self.assertIs(reader.bases[player], bases[player])
                        await SnapshotPinnedBaseReader.load(context, reader=reader)
                        self.assertEqual(read.await_count, 0)
        run_async(check())

    def test_independent_conflicts_aggregate_before_parent_lookup(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, players, history, _ = bundle
                stale = await live_started(bundle)
                await live_tick(bundle)
                heads = (PlayerHeadExpectation(player_uid="p1",
                    expected_head=PlayerSnapshotRef(player_uid="p1", snapshot_id="absent")),)
                with patch.object(history, "read", wraps=history.read) as read:
                    with self.assertRaises(_SnapshotValidationRefused) as caught:
                        async with commits.transaction("candidate") as scope:
                            await SqliteSnapshotExpectedContext(world, players, history).assign(
                                request(stale, players=heads, timeline="wrong"), scope=scope.read_scope)
                    self.assertEqual(tuple(issue.code for issue in caught.exception.diagnostics), (
                        SnapshotApplyCode.WORLD_EXPECTATION_MISMATCH,
                        SnapshotApplyCode.PLAYER_EXPECTATION_MISMATCH,
                        SnapshotApplyCode.ACTIVE_TIMELINE_MISMATCH))
                    self.assertEqual(read.await_count, 0)
        run_async(check())

    def test_invalid_turn_and_missing_parent_are_distinct(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, players, history, _ = bundle
                expected = await live_started(bundle)
                guard = SqliteSnapshotExpectedContext(world, players, history)
                with self.assertRaises(_SnapshotValidationRefused) as caught:
                    async with commits.transaction("candidate") as scope:
                        await guard.assign(request(expected, turn=2), scope=scope.read_scope)
                self.assertEqual(caught.exception.diagnostics[0].code, SnapshotApplyCode.TURN_SEQUENCE_MISMATCH)
                await live_tick(bundle)
                expected = await world.read("w1")
                with patch.object(history, "read", return_value=None):
                    with self.assertRaises(PublicationInfrastructureError):
                        async with commits.transaction("candidate") as scope:
                            await guard.assign(request(expected, turn=2), scope=scope.read_scope)
        run_async(check())
