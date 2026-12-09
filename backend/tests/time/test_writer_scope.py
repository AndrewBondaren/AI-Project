"""Real borrowed transactions: operation, collision, cancellation and unknown."""

import asyncio
import unittest
from dataclasses import replace

from app.application.publication.errors import PublicationInfrastructureError, UnknownCommitOutcome
from app.application.time.encoding.historyCodec import TimeHistoryCodec
from app.application.time.integration.errors import TimeCommitInfrastructureError
from app.application.time.storage.historyErrors import TimeHistoryInfrastructureError
from app.application.time.storage.acceptedStateReader import TimeAcceptedStateReader
from app.application.time.storage.commitBinding import TimeCommitBinding
from app.dataModel.time.results.commit import TimeCommitFaultCode
from app.dataModel.time.results.history import TimeHistoryFaultCode
from app.dataModel.time.storage.append import TimeStateAppend
from app.dataModel.time.storage.state import CLOCK_SECTION, PublicationTimeState, TimeClockState
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.reads.sectionSource import InitialSectionSource
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from app.db.models.timeStates import TimePublicationRow, TimeSnapshotRow
from app.db.repositories.sqlite.time.stateStore import SqliteTimeStateStore
from app.db.repositories.sqlite.timeStateReader import SqliteTimeStateReader
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.snapshotCore.support.artifactFixtures import preparing, close_preparation
from tests.time.publicApplyFixture import TIME_TEST_BINDING
from tests.time.test_public_apply import batch


class WriterScopeTests(unittest.TestCase):
    def test_borrowed_scope_failures_never_create_partial_durable_rows(self):
        async def check(mode: str):
            async with live_database() as bundle:
                db, commits, world, _, _, _ = bundle
                initial = await live_started(bundle)
                patch = batch(initial).sections[0].patches[0]
                async with commits.transaction("fixture") as scope:
                    payload = PublicationTimeState(publication=initial, state=TimeClockState(point=patch.proposal.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, payload.model_dump_json()))
                lease = await preparing(bundle, "op")
                await close_preparation(bundle, lease, ready=True)
                target = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="target")
                request = TimeStateAppend(operation_id="op", snapshot=target, patch=patch,
                    next_publication=WorldPublicationRef(world_uid="w1", publication_id="next", pack_hash=initial.pack_hash,
                        snapshot_head=target, active_timeline_id="t1", gameplay_started=True),
                    source=InitialSectionSource(query_publication=initial, source_publication=initial, section_key=CLOCK_SECTION))
                limits = replace(TIME_TEST_BINDING.limits, max_bytes=1) if mode == "budget" else TIME_TEST_BINDING.limits
                binding = TimeCommitBinding(TimeAcceptedStateReader(SqliteTimeStateReader(world._access)),
                    SqliteTimeStateStore(world._access, TimeHistoryCodec(limits)))
                expected = (UnknownCommitOutcome if mode == "missing-parent" else
                    asyncio.CancelledError if mode == "cancel" else
                    TimeHistoryInfrastructureError if mode == "budget" else TimeCommitInfrastructureError)
                with self.assertRaises(expected) as caught:
                    async with commits.transaction("foreign" if mode == "operation" else "op") as scope:
                        writer = binding.bind(scope)
                        await writer.append(request)
                        # Both children exist before the parent metadata, within this transaction only.
                        self.assertIsNotNone(await world._access.one_row(scope, TimeSnapshotRow,
                            "SELECT * FROM time_snapshot_states WHERE snapshot_id='target'"))
                        self.assertIsNotNone(await world._access.one_row(scope, TimeSnapshotHistoryRow,
                            "SELECT * FROM time_snapshot_history WHERE snapshot_id='target'"))
                        if mode == "cancel":
                            raise asyncio.CancelledError
                        if mode == "collision":
                            await writer.append(request)
                if mode in ("operation", "collision"):
                    assert isinstance(caught.exception, TimeCommitInfrastructureError)
                    self.assertIs(caught.exception.issues[0].code,
                        TimeCommitFaultCode.APPEND_PROVENANCE_MISMATCH if mode == "operation" else TimeCommitFaultCode.TARGET_COLLISION)
                if mode == "budget":
                    assert isinstance(caught.exception, TimeHistoryInfrastructureError)
                    self.assertIs(caught.exception.issues[0].code, TimeHistoryFaultCode.HISTORY_DECODE_REJECTED)
                    self.assertEqual(caught.exception.issues[0].expected_operation_id, "op")
                    self.assertIsNotNone(caught.exception.__cause__)
                with self.assertRaises(PublicationInfrastructureError):
                    await writer.append(request)
                async with live_database(db.path, seed=False) as reopened:
                    async with reopened[1].read_scope() as scope:
                        self.assertEqual(await reopened[2]._access.all_rows(scope, TimeSnapshotRow,
                            "SELECT * FROM time_snapshot_states"), [])
                        self.assertEqual(await reopened[2]._access.all_rows(scope, TimeSnapshotHistoryRow,
                            "SELECT * FROM time_snapshot_history"), [])
                    self.assertEqual(await reopened[2].read("w1"), initial)
        for mode in ("operation", "collision", "cancel", "missing-parent", "budget"):
            with self.subTest(mode=mode):
                run_async(check(mode))
