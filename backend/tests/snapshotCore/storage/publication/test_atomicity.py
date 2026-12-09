from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from tests.snapshotCore.support.mockRequestCodec import mock_request_codec
from app.application.worldSnapshot.validation.retentionClosure import retention_closure
from app.dataModel.worldSnapshot.sections.retention import SectionHistoryRetention
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
from app.dataModel.patch.changes.header import PatchRef
"""Append-only schema and rollback probes, not a production transaction adapter."""

import sqlite3
import unittest
import asyncio
import threading
from contextlib import closing
from unittest.mock import patch
from app.application.publication.errors import UnknownCommitOutcome
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationPhase, OperationKind
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationTerminal
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult as SnapshotApplyResult
from tests.snapshotCore.support.fakeSection import FakeSectionRefused, FakeTargetIssue, HeaderOnlyPatch
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.sections.section import DomainSection, SectionHeader
from app.dataModel.patch.changes.header import PatchHeader


def attempt_request(operation_id, expected, heads=(), sections=()):
    return PatchSet[DomainSection[HeaderOnlyPatch]](format_version=1, operation_id=operation_id,
        preparation_fingerprint="a" * 64, world_uid=expected.world_uid,
        timeline_id=expected.active_timeline_id, turn_id=2, expected_world=expected,
        expected_players=heads, sections=sections)
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from tests.snapshotCore.support.diagnostics import target_issue
from app.db.mapper import from_row, to_row
from tests.snapshotCore.support.fixtures import (
    CORE_MODELS, new_database, started, tick, stage, operation, insert, snapshot_values,
    run_async, live_database, live_started, live_tick, close_writers,
)


class AtomicSnapshotCommitTests(unittest.TestCase):
    def test_terminal_codec_and_historical_evidence_boundaries(self):
        from dataclasses import replace
        from app.application.publication.errors import PublicationInfrastructureError
        from app.db.repositories.sqlite.snapshotCore.operations.terminalCodec import StoredTerminalCodec

        async def check():
            async with live_database() as bundle:
                await live_started(bundle)
                _, result = await live_tick(bundle)
                codec = StoredTerminalCodec(binding=bundle[-1].result_binding)
                row = codec.encode(result)
                self.assertEqual(codec.decode(row), result)
                for changes in ({"outcome_checksum": "0" * 64}, {"outcome_kind": "unknown"},
                                {"format_version": 2}, {"operation_id": "other"},
                                {"category": "conflict"}):
                    with self.subTest(changes=changes), self.assertRaises((PublicationInfrastructureError, ValueError)):
                        codec.decode(replace(row, **changes))
                # A newer head must not invalidate the earlier terminal's historical refs.
                await live_tick(bundle, "next")
                async with bundle[1].read_scope() as scope:
                    await bundle[-1]._evidence.check(scope, result)
                    forged = result.model_copy(update={"operation_id": "missing"})
                    with self.assertRaises(PublicationInfrastructureError):
                        await bundle[-1]._evidence.check(scope, forged)
                self.assertEqual((await bundle[-1].read("tick")).terminal, result)
        run_async(check())

    def test_typed_row_boundary_shape_values_and_scope(self):
        from app.application.publication.errors import PublicationInfrastructureError
        from app.db.models.snapshotCore.operationRows import PublicationOperationRow
        from app.db.repositories.sqlite.shared.validation.rowValues import _values

        async def check():
            async with live_database() as bundle:
                await live_started(bundle)
                access = bundle[2]._access
                sql = "SELECT * FROM publication_operations ORDER BY operation_id"
                async with bundle[1].read_scope() as scope:
                    rows = await access.all_rows(scope, PublicationOperationRow, sql)
                    self.assertTrue(rows)
                    self.assertTrue(all(isinstance(row, PublicationOperationRow) for row in rows))
                    self.assertEqual(await access.one_row(scope, PublicationOperationRow, sql), rows[0])
                    self.assertIsNone(await access.one_row(scope, PublicationOperationRow, sql + " LIMIT 0"))
                    self.assertEqual(await access.all_rows(scope, PublicationOperationRow, sql + " LIMIT 0"), [])
                    for read in (access.one_row, access.all_rows):
                        with self.assertRaises(PublicationInfrastructureError):
                            await read(scope, PublicationOperationRow, "SELECT operation_id FROM publication_operations")
                    # Mapping must preserve invalid scalars for strict boundary validation.
                    corrupt = await access.one_row(scope, PublicationOperationRow,
                        "SELECT 5 AS operation_id, world_uid, kind, preparation_fingerprint FROM publication_operations LIMIT 1")
                    self.assertIsNotNone(corrupt)
                    with self.assertRaises(PublicationInfrastructureError):
                        _values(uids=(corrupt.operation_id,))
                    async with live_database(bundle[0].path, seed=False) as other:
                        with self.assertRaises(PublicationInfrastructureError):
                            await other[2]._access.one_row(scope, PublicationOperationRow, sql)
                for read in (access.one_row, access.all_rows):
                    with self.assertRaises(PublicationInfrastructureError):
                        await read(scope, PublicationOperationRow, sql)
        run_async(check())

    def test_artifact_read_leaf_active_release_and_scope_guards(self):
        from app.application.publication.errors import PublicationInfrastructureError
        from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts

        async def check():
            async with live_database() as bundle:
                with closing(sqlite3.connect(bundle[0].path)) as conn, conn:
                    _, hold, _, _ = stage(conn)
                    close_writers(conn)
                leaf = SqliteOperationArtifacts(bundle[2]._access)
                async with bundle[1].read_scope() as scope:
                    refs = await leaf.read(scope, "stage")
                    self.assertEqual(len(refs), 1)
                    async with live_database(bundle[0].path, seed=False) as other:
                        with self.assertRaises(PublicationInfrastructureError):
                            await other[-1]._artifacts.read(scope, "stage")
                with self.assertRaises(PublicationInfrastructureError):
                    await leaf.read(scope, "stage")
                self.assertEqual(refs, (await bundle[-1].read("stage")).leased_artifacts)
                with closing(sqlite3.connect(bundle[0].path)) as conn, conn:
                    insert(conn, "artifact_holder_events", **{**hold, "event_id": "released",
                           "predecessor_id": hold["event_id"], "event_seq": 2, "event_kind": "release"})
                async with bundle[1].read_scope() as scope:
                    self.assertEqual(await leaf.read(scope, "stage"), ())
        run_async(check())

    def setUp(self):
        self.conn = new_database()
        self.addCleanup(self.conn.close)

    def test_every_core_table_forbids_update_delete_and_replace_with_recursive_triggers_off(self):
        started(self.conn)
        tick(self.conn, players=("p1",))
        stage(self.conn)
        self.assertEqual(self.conn.execute("PRAGMA recursive_triggers").fetchone()[0], 0)
        for model in CORE_MODELS:
            table, key = model.__table__, model.__pk__
            row = self.conn.execute(f"SELECT * FROM {table} LIMIT 1").fetchone()
            self.assertIsNotNone(row, table)
            values = dict(row)
            for statement, args in (
                (f"UPDATE {table} SET {key}={key} WHERE {key}=?", (row[key],)),
                (f"DELETE FROM {table} WHERE {key}=?", (row[key],)),
                (f"INSERT OR REPLACE INTO {table} ({','.join(values)}) VALUES ({','.join('?' for _ in values)})", tuple(values.values())),
            ):
                with self.subTest(table=table, statement=statement), self.assertRaises(sqlite3.IntegrityError):
                    self.conn.execute(statement, args)
            self.assertEqual(dict(self.conn.execute(f"SELECT * FROM {table} WHERE {key}=?", (row[key],)).fetchone()), values)

    def test_mapper_roundtrip_and_frozen_rows_cover_every_table(self):
        started(self.conn)
        tick(self.conn, players=("p1",))
        stage(self.conn)
        for model in CORE_MODELS:
            row = self.conn.execute(f"SELECT * FROM {model.__table__} LIMIT 1").fetchone()
            mapped = from_row(model, row)
            names, values = to_row(mapped)
            self.assertEqual(dict(zip(names, values)), dict(row))

    def test_schema_failure_rolls_back_prepared_snapshot_rows_without_advancing_heads(self):
        started(self.conn)
        self.conn.execute("SAVEPOINT snapshot_attempt")
        operation(self.conn, "failed")
        insert(self.conn, "world_snapshots", **snapshot_values(self.conn, "failed"))
        with self.assertRaises(sqlite3.IntegrityError):
            insert(self.conn, "player_publications", publication_id="bad", player_uid="p1", predecessor_id=None,
                   publication_seq=1, player_snapshot_id="missing", operation_id="failed")
        self.conn.execute("ROLLBACK TO snapshot_attempt")
        self.conn.execute("RELEASE snapshot_attempt")
        self.assertEqual(self.conn.execute("SELECT count(*) FROM world_snapshots").fetchone()[0], 0)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM publication_operations WHERE operation_id='failed'").fetchone()[0], 0)
        self.assertEqual(self.conn.execute("SELECT snapshot_head_id FROM world_publications ORDER BY publication_seq DESC LIMIT 1").fetchone()[0], None)

    def test_adapter_world_player_history_and_outcome_commit_or_rollback_as_one(self):
        async def check():
            async with live_database() as bundle:
                expected = await live_started(bundle)
                claims = []
                with self.assertRaises(RuntimeError):
                    await live_tick(bundle, "failed", fail=True, claims=claims)
                self.assertEqual(await bundle[2].read("w1"), expected)
                self.assertIsNone(await bundle[3].read("p1"))
                async with bundle[0].conn.execute("SELECT count(*) FROM world_snapshots") as cursor:
                    self.assertEqual((await cursor.fetchone())[0], 0)
                refusal = SnapshotApplyResult(category=SnapshotApplyOutcomeKind.CONFLICT, operation_id="failed",
                    request_fingerprint="b" * 64, committed=None, diagnostics=(target_issue("conflict"),))
                await bundle[-1].record_refusal(claims[0], refusal)
                self.assertEqual((await bundle[-1].read("failed")).terminal, refusal)
                claim, success = await live_tick(bundle)
                self.assertEqual((await bundle[-1].read("tick")).terminal, success)
                self.assertEqual((await bundle[2].read("w1")).snapshot_head, success.committed.world_snapshot)
                self.assertEqual(await bundle[3].read("p1"), success.committed.player_snapshots[0])
        run_async(check())

    def test_adapter_lost_commit_ack_quarantines_connection_and_recovers_terminal(self):
        async def check():
            async with live_database() as bundle:
                await live_started(bundle)
                db, commits, world, players, history, operations = bundle
                original = commits.driver.commit
                reached_commit, release_commit = asyncio.Event(), asyncio.Event()
                async def lose_ack(conn):
                    async with conn.execute("SELECT count(*) FROM world_snapshots WHERE operation_id='tick'") as cursor:
                        publication = bool((await cursor.fetchone())[0])
                    if publication:
                        reached_commit.set()
                        await release_commit.wait()
                    cancelled = await original(conn)
                    if publication:
                        raise OSError("lost COMMIT acknowledgement")
                    return cancelled
                claims = []
                with patch.object(commits.driver, "commit", lose_ack):
                    pending = asyncio.create_task(live_tick(bundle, claims=claims))
                    await reached_commit.wait()
                    queued = asyncio.create_task(operations.read("tick"))
                    await asyncio.sleep(0.02)
                    self.assertFalse(queued.done())
                    release_commit.set()
                    with self.assertRaises(UnknownCommitOutcome):
                        await pending
                    with self.assertRaises(UnknownCommitOutcome):
                        await queued
                with self.assertRaises(UnknownCommitOutcome):
                    await operations.read("tick")
                with self.assertRaises(UnknownCommitOutcome):
                    await operations.record_refusal(claims[0], SnapshotApplyResult(category=SnapshotApplyOutcomeKind.REJECTED,
                        operation_id="tick", request_fingerprint="b" * 64, committed=None,
                        diagnostics=(target_issue("must not replace unknown outcome"),)))
                async with live_database(db.path, seed=False) as recovery:
                    result = (await recovery[-1].read("tick")).terminal
                    self.assertIs(result.category, SnapshotApplyOutcomeKind.COMMITTED)
                    with patch.object(recovery[2], "read", side_effect=AssertionError("retry must not read current targets")):
                        retry = await recovery[-1].claim_publication(OperationKind.SNAPSHOT_APPLY, "tick", "w1", "a" * 64, "b" * 64)
                    self.assertIsInstance(retry, PublicationTerminal)
                    self.assertEqual(retry.record.terminal, result)
        run_async(check())

    def test_lost_rollback_ack_and_failed_close_keep_registry_quarantined(self):
        async def check():
            async with live_database() as bundle:
                expected = await live_started(bundle)
                db, commits, world, players, history, operations = bundle
                rollback = commits.driver.rollback
                async def lose_ack(conn):
                    async with conn.execute("SELECT count(*) FROM world_snapshots WHERE operation_id='tick'") as cursor:
                        publication = bool((await cursor.fetchone())[0])
                    cancelled = await rollback(conn)
                    if publication:
                        raise OSError("lost ROLLBACK acknowledgement")
                    return cancelled
                async def failed_close(conn):
                    raise OSError("driver close failed")
                with patch.object(commits.driver, "rollback", lose_ack), patch.object(commits.driver, "close", failed_close):
                    with self.assertRaises(UnknownCommitOutcome):
                        await live_tick(bundle, fail=True)
                with self.assertRaises(UnknownCommitOutcome):
                    await operations.read("tick")
                with self.assertRaises(UnknownCommitOutcome):
                    async with commits.transaction("retry"):
                        self.fail("quarantined connection must not issue a scope")
                async with live_database(db.path, seed=False) as recovery:
                    self.assertEqual(await recovery[2].read("w1"), expected)
                    self.assertIsNone((await recovery[-1].read("tick")).terminal)
        run_async(check())

    def test_adapter_body_cancellation_rolls_back_without_fabricating_a_terminal(self):
        async def check():
            async with live_database() as bundle:
                expected = await live_started(bundle)
                entered, hold = asyncio.Event(), asyncio.Event()
                pending = asyncio.create_task(live_tick(bundle, entered=entered, hold=hold))
                await entered.wait()
                pending.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await pending
                self.assertEqual(await bundle[2].read("w1"), expected)
                self.assertIsNone(await bundle[3].read("p1"))
                record = await bundle[-1].read("tick")
                self.assertIs(record.phase, OperationPhase.APPLYING)
                self.assertIsNone(record.terminal)
        run_async(check())

    def test_adapter_commit_cancellation_drains_worker_before_releasing_gate(self):
        async def check():
            async with live_database() as bundle:
                await live_started(bundle)
                entered = asyncio.Event()
                worker_started, release = threading.Event(), threading.Event()
                def trace(sql):
                    if sql == "COMMIT" and entered.is_set():
                        worker_started.set()
                        if not release.wait(5):
                            raise AssertionError("test failed to release COMMIT worker")
                await bundle[0].conn.set_trace_callback(trace)
                pending = asyncio.create_task(live_tick(bundle, entered=entered))
                try:
                    self.assertTrue(await asyncio.to_thread(worker_started.wait, 4))
                    pending.cancel()
                    observer = asyncio.create_task(bundle[2].read("w1"))
                    await asyncio.sleep(0.02)
                    self.assertFalse(pending.done())
                    self.assertFalse(observer.done())
                    release.set()
                    with self.assertRaises(asyncio.CancelledError):
                        await pending
                    self.assertIsNotNone((await observer).snapshot_head)
                    result = (await bundle[-1].read("tick")).terminal
                    self.assertIs(result.category, SnapshotApplyOutcomeKind.COMMITTED)
                finally:
                    release.set()
                    await bundle[0].conn.set_trace_callback(None)
                    if not pending.done():
                        await pending
        run_async(check())

    def test_adapter_cancellation_while_rolling_back_does_not_become_the_original_error(self):
        async def check():
            async with live_database() as bundle:
                expected = await live_started(bundle)
                publication_written, worker_started, release = threading.Event(), threading.Event(), threading.Event()
                def trace(sql):
                    if sql.startswith("INSERT INTO world_publications") and "tick-pub" in sql:
                        publication_written.set()
                    if sql == "ROLLBACK" and publication_written.is_set():
                        worker_started.set()
                        release.wait(5)
                await bundle[0].conn.set_trace_callback(trace)
                pending = asyncio.create_task(live_tick(bundle, fail=True))
                try:
                    self.assertTrue(await asyncio.to_thread(worker_started.wait, 4))
                    pending.cancel()
                    await asyncio.sleep(0.02)
                    self.assertFalse(pending.done())
                    release.set()
                    with self.assertRaises(asyncio.CancelledError):
                        await pending
                    await bundle[0].conn.set_trace_callback(None)
                    self.assertEqual(await bundle[2].read("w1"), expected)
                    self.assertIsNone((await bundle[-1].read("tick")).terminal)
                finally:
                    release.set()
                    await bundle[0].conn.set_trace_callback(None)
                    if not pending.done():
                        await pending
        run_async(check())


class AssignedPublicationTests(unittest.TestCase):
    def test_conflict_rollback_requires_acknowledgement(self):
        from app.application.publication.errors import UnknownCommitOutcome
        from app.application.worldSnapshot.service.snapshotAttemptErrors import SnapshotCasConflict
        from app.dataModel.worldSnapshot.results.publication import (
            CasConflictTrace, CasDecision, CasStep, CasTransactionOutcome,
            ObservedPublication, WorldCasMismatch,
        )

        async def check(mode):
            async with live_database() as bundle:
                db, commits, world, *_ = bundle
                base = await live_started(bundle)
                mismatch = WorldCasMismatch("candidate", base, base,
                                            ObservedPublication(base.publication_id, "start"), ())
                conflict = SnapshotCasConflict(CasConflictTrace(
                    mismatch, (CasStep("candidate", base, CasDecision.MISMATCH),)))
                rollback = commits.driver.rollback

                async def rollback_fault(conn):
                    self.assertIs(conflict.trace.transaction_outcome, CasTransactionOutcome.PENDING)
                    if mode == "active":
                        return False
                    await rollback(conn)
                    raise OSError("lost rollback acknowledgement")

                with patch.object(commits.driver, "rollback", side_effect=rollback_fault):
                    with self.assertRaises(UnknownCommitOutcome):
                        async with commits.transaction("candidate"):
                            if mode == "ended":
                                await rollback(db.main_conn)
                            raise conflict
                self.assertIs(conflict.trace.transaction_outcome, CasTransactionOutcome.PENDING)
                self.assertEqual(conflict.trace.steps[0].decision, CasDecision.MISMATCH)
        for mode in ("error", "active", "ended"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_handlers_and_sqlite_cas_share_target_and_rollback(self):
        from unittest.mock import Mock, AsyncMock
        from app.application.publication.errors import PublicationInfrastructureError
        from app.db.models.snapshotCore.operationRows import PublicationOperationRow
        from app.application.patch.registry.sectionRegistry import SectionRegistry, BoundSectionHandler
        from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
        from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
        from app.application.worldSnapshot.service.snapshotAttemptErrors import SnapshotCasConflict, _ApplyRefused
        from app.dataModel.patch.results.sectionResult import SectionApplyReceipt, SectionRefused
        from app.dataModel.patch.sections.section import SectionHeader
        from app.dataModel.registryKey import RegistryKey
        from app.dataModel.patch.registry.sectionMetadata import PatchSectionRegistry
        from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation
        from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, WorldSnapshotRef
        from app.dataModel.worldSnapshot.metadata.envelope import PlayerSnapshotMetadata, WorldSnapshotMetadata
        from tests.snapshotCore.support.fixtures import STAMP

        async def check(mode):
            async with live_database() as bundle, live_database(bundle[0].path, seed=False) as peer:
                db, commits, world, player_store, history, operations = bundle
                base = await live_started(bundle)
                before = base
                if mode == "conflict":
                    base = base.model_copy(update={"publication_id": "stale-expectation"})
                op = "candidate"
                await operations.claim_publication(OperationKind.SNAPSHOT_APPLY, op, "w1", "a"*64, "b"*64)
                assigned = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="candidate-world")
                registry = Mock(spec=SectionRegistry)
                registry.diagnostic_types = frozenset({FakeTargetIssue})
                service = SnapshotAttemptSteps(registry, world, player_store, history,
                    publication_binding=operations.result_binding, operations=operations, request_codec=mock_request_codec(registry))
                player_refs = ()
                expectations = ()
                if mode in ("players", "conflict", "player_conflict", "player_error", "player_cancel"):
                    async with db.transaction():
                        await db.conn.execute("INSERT INTO character_sheet(character_uid,character_type,display_name,"
                                              "world_uid,created_at) VALUES ('p2','player','p2','w1',?)", (STAMP,))
                    player_refs = tuple(PlayerSnapshotRef(player_uid=uid, snapshot_id=f"candidate-{uid}")
                                        for uid in ("p2", "p1"))
                    stale = PlayerSnapshotRef(player_uid="p2", snapshot_id="stale")
                    expectations = (PlayerHeadExpectation(player_uid="p1", expected_head=None),
                                    PlayerHeadExpectation(player_uid="p2", expected_head=None))
                committed = mode in ("success", "players")
                sections = []
                handlers = []
                targets = []

                outer_scope = None
                refused = SectionRefused(category=SnapshotApplyOutcomeKind.REJECTED,
                    diagnostics=(target_issue("refused"),))
                faults = {"metadata_error": PublicationInfrastructureError("after append"),
                          "metadata_cancel": asyncio.CancelledError("after append"),
                          "player_error": PublicationInfrastructureError("second player CAS"),
                          "player_cancel": asyncio.CancelledError("second player CAS")}

                async def apply(section, ctx):
                    self.assertIs(ctx.scope, outer_scope)
                    targets.append(ctx.next_publication)
                    await operations._access.insert(ctx.scope, PublicationOperationRow(
                        f"marker-{section.header.key}", "w1", OperationKind.SNAPSHOT_APPLY.value, "a" * 64))
                    if mode == "refuse" and section.header.key == "two":
                        return refused
                    return SectionApplyReceipt(section_key=section.header.key, states=(), history=(), changed=())

                for key in ("one", "two", "three"):
                    header = SectionHeader(key=RegistryKey[PatchSectionRegistry](key), format_version=1, depends_on=())
                    sections.append(DomainSection[HeaderOnlyPatch](header=header, patches=(
                        HeaderOnlyPatch(header=PatchHeader(ref=PatchRef(operation_id=op, section_key=header.key, ordinal=0),
                            format_version=1, depends_on=(), artifacts=())),)))
                    handler = Mock(spec=BoundSectionHandler)
                    handler.apply = AsyncMock(side_effect=apply)
                    from app.dataModel.patch.results.sectionResult import SectionAccepted
                    handler.validate = AsyncMock(return_value=SectionAccepted())
                    handlers.append(handler)
                registry.resolve.side_effect = lambda section: handlers[[s.header.key for s in sections].index(section.header.key)]
                request = attempt_request(op, base, expectations, tuple(sections))

                async def execute():
                    nonlocal outer_scope
                    async with commits.transaction(op) as scope:
                        outer_scope = scope
                        validation = await service._validation.validate(request, scope=scope.read_scope, resolved_dependencies=())
                        bases = await service._bases.load(validation, reader=SnapshotAttemptMetadataReader(history, scope.read_scope))
                        async with service._apply_to_target(scope, validation, request.sections, assigned, player_refs,
                                bases=bases, request=request) as (ctx, receipts):
                            await history.append(scope, WorldSnapshotMetadata(ref=assigned, parent=base.snapshot_head,
                                operation_id=op, turn_id=1, created_at=STAMP, envelope_format_version=1,
                                base_pack_hash=base.pack_hash, states=(), history=()), receipts)
                            for ref in ctx.player_snapshots:
                                await history.append(scope, PlayerSnapshotMetadata(ref=ref, parent=None, operation_id=op,
                                    turn_id=1, created_at=STAMP, envelope_format_version=1, states=(),
                                    history=()), receipts)
                            if mode in ("metadata_error", "metadata_cancel"):
                                raise faults[mode]

                compare_player = player_store.compare_append
                async def compare_or_fail(scope, head, ref, operation_id):
                    if mode == "player_conflict" and head.player_uid == "p2":
                        return await compare_player(scope, head.model_copy(update={"expected_head": stale}), ref, operation_id)
                    if mode in ("player_error", "player_cancel") and head.player_uid == "p2":
                        # Observe p1's real new head inside the still-uncommitted writer transaction.
                        self.assertEqual(await player_store.read("p1", scope=scope.read_scope), player_refs[1])
                        raise faults[mode]
                    return await compare_player(scope, head, ref, operation_id)

                with (patch.object(world, "compare_append", wraps=world.compare_append) as cas,
                      patch.object(player_store, "compare_append", side_effect=compare_or_fail) as player_cas):
                    if committed:
                        await execute()
                    elif mode in faults:
                        with self.assertRaises(type(faults[mode])) as error:
                            await execute()
                        self.assertIs(error.exception, faults[mode])
                    elif mode == "refuse":
                        with self.assertRaises(_ApplyRefused) as error:
                            await execute()
                        self.assertIs(error.exception.refusal, refused)
                    else:
                        with self.assertRaises(SnapshotCasConflict) as error:
                            await execute()
                        self.assertIs(error.exception.category, SnapshotApplyOutcomeKind.CONFLICT)
                        trace = error.exception.trace
                        self.assertEqual(trace.transaction_outcome.value, "rolled_back")
                        mismatch = trace.mismatch
                        self.assertEqual(mismatch.operation_id, op)
                        self.assertEqual(trace.steps[0].target, targets[0])
                        self.assertTrue(all(step.operation_id == op for step in trace.steps))
                        if mode == "conflict":
                            self.assertEqual([s.decision.value for s in trace.steps], ["mismatch"])
                            self.assertEqual((mismatch.expected, mismatch.observed), (base, before))
                            self.assertEqual(mismatch.differing_fields, ("publication_id",))
                            self.assertEqual(mismatch.publication.publication_id, before.publication_id)
                            self.assertEqual(mismatch.publication.operation_id, "start")
                        else:
                            self.assertEqual([s.target for s in trace.steps[1:]], list(reversed(player_refs)))
                            self.assertEqual([s.decision.value for s in trace.steps], ["applied", "applied", "mismatch"])
                            self.assertEqual(mismatch.expected, expectations[1].model_copy(update={"expected_head": stale}))
                            self.assertIsNone(mismatch.observed)
                            self.assertIsNone(mismatch.publication)
                    self.assertEqual(len(targets), 2 if mode == "refuse" else 3)
                    self.assertTrue(all(target is targets[0] for target in targets))
                    if mode == "refuse":
                        handlers[2].apply.assert_not_awaited()
                    if mode in ("refuse", "metadata_error", "metadata_cancel"):
                        cas.assert_not_awaited()
                    else:
                        self.assertIs(cas.await_args.args[2], targets[0])
                    if mode == "conflict":
                        player_cas.assert_not_awaited()
                    by_uid = {ref.player_uid: ref for ref in player_refs}
                    self.assertEqual([call.args for call in player_cas.await_args_list],
                                     [(outer_scope, head, by_uid[head.player_uid], op) for head in expectations]
                                     if mode != "conflict" else [])
                for ref in player_refs:
                    self.assertEqual(await peer[3].read(ref.player_uid), ref if committed else None)
                    self.assertEqual((await peer[4].read(ref)) is not None, committed)
                self.assertEqual(await peer[2].read("w1"), targets[0] if committed else before)
                self.assertEqual((await peer[4].read(assigned)) is not None, committed)
                async with peer[0].conn.execute("SELECT name FROM worlds WHERE world_uid='w1'") as cur:
                    self.assertEqual((await cur.fetchone())[0], "w1")
                async with peer[0].conn.execute("SELECT operation_id FROM publication_operations "
                                                "WHERE operation_id LIKE 'marker-%' ORDER BY operation_id") as cur:
                    self.assertEqual([row[0] for row in await cur.fetchall()],
                                     ["marker-one", "marker-three", "marker-two"] if committed else [])
        for mode in ("success", "refuse", "conflict", "metadata_error", "metadata_cancel", "players", "player_conflict",
                     "player_error", "player_cancel"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_existing_player_conflict_keeps_competing_publication_after_head_moves(self):
        from app.application.patch.registry.sectionRegistry import SectionRegistry
        from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
        from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
        from app.application.worldSnapshot.service.snapshotAttemptErrors import SnapshotCasConflict
        from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation

        async def check():
            async with live_database() as bundle, live_database(bundle[0].path, seed=False) as peer:
                _, commits, world, players, history, operations = bundle
                await live_started(bundle)
                _, prior = await live_tick(bundle)
                base = prior.committed.publication
                observed, = prior.committed.player_snapshots
                async with peer[0].conn.execute(
                    "SELECT publication_id, operation_id FROM player_publications WHERE player_snapshot_id=?",
                    (observed.snapshot_id,),
                ) as cursor:
                    source = tuple(await cursor.fetchone())
                op = "candidate"
                target = observed.model_copy(update={"snapshot_id": "candidate-player"})
                snapshot = base.snapshot_head.model_copy(update={"snapshot_id": "candidate-world"})
                head = PlayerHeadExpectation(player_uid=observed.player_uid, expected_head=None)
                await operations.claim_publication(OperationKind.SNAPSHOT_APPLY, op, "w1", "a"*64, "b"*64)
                service = SnapshotAttemptSteps(registry := SectionRegistry(FakeSectionRefused), world, players, history,
                    publication_binding=operations.result_binding, operations=operations, request_codec=mock_request_codec(registry))
                request = attempt_request(op, base, (head,))
                with self.assertRaises(SnapshotCasConflict) as error:
                    async with commits.transaction(op) as scope:
                        validation = await service._validation.validate(request, scope=scope.read_scope, resolved_dependencies=())
                        bases = await service._bases.load(validation, reader=SnapshotAttemptMetadataReader(history, scope.read_scope))
                        async with service._apply_to_target(scope, validation, request.sections, snapshot, (target,),
                                bases=bases, request=request) as (ctx, receipts):
                            # Only the tentative world CAS needs a persisted target.
                            parent = bases[base.snapshot_head]
                            metadata = parent.model_copy(update={"ref": snapshot, "parent": base.snapshot_head,
                                                                 "operation_id": op, "turn_id": 2})
                            await history.append(scope, metadata, receipts)
                trace = error.exception.trace
                self.assertEqual(await peer[2].read("w1"), base)
                self.assertIsNone(await peer[4].read(snapshot))
                await live_tick(peer, "later")
                self.assertNotEqual(await players.read(observed.player_uid), observed)
                self.assertEqual((trace.mismatch.expected, trace.mismatch.observed), (head, observed))
                self.assertEqual((trace.mismatch.publication.publication_id, trace.mismatch.publication.operation_id),
                                 source)
        run_async(check())

    def test_invalid_participants_refused_before_handlers_metadata_or_cas(self):
        from unittest.mock import AsyncMock, Mock
        from app.application.patch.registry.sectionRegistry import SectionRegistry
        from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
        from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
        from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation
        from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, WorldSnapshotRef

        async def check():
            async with live_database() as bundle:
                base = await live_started(bundle)
                registry = Mock(spec=SectionRegistry)
                registry.diagnostic_types = frozenset({FakeTargetIssue})
                registry.resolve.side_effect = AssertionError("invalid participants reached handler dispatch")
                p1 = PlayerSnapshotRef(player_uid="p1", snapshot_id="s1")
                p2 = PlayerSnapshotRef(player_uid="p2", snapshot_id="s2")
                h1 = PlayerHeadExpectation(player_uid="p1", expected_head=None)
                h2 = PlayerHeadExpectation(player_uid="p2", expected_head=None)
                snapshot = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="assigned")
                service = SnapshotAttemptSteps(registry, bundle[2], bundle[3], bundle[4],
                    publication_binding=bundle[-1].result_binding, operations=bundle[-1], request_codec=mock_request_codec(registry))
                from pydantic import ValidationError
                with self.assertRaises(ValidationError):
                    attempt_request("candidate", base, (h1, h1))
                with (patch.object(bundle[2], "compare_append", new_callable=AsyncMock) as world_cas,
                      patch.object(bundle[3], "compare_append", new_callable=AsyncMock) as player_cas):
                    for case, heads, refs in (
                        ("missing", (h1, h2), (p1,)), ("extra", (h1,), (p1, p2)),
                        ("duplicate ref", (h1,), (p1, p1)),
                    ):
                        with self.subTest(case=case):
                            async with bundle[1].transaction("candidate") as scope:
                                request = attempt_request("candidate", base, heads)
                                ctx = service._contexts.build(request, scope=scope.read_scope, resolved_dependencies=())
                                with self.assertRaisesRegex(ValueError, "expected participants"):
                                    async with service._apply_to_target(scope, ctx, request.sections, snapshot, refs,
                                            bases={}, request=request):
                                        self.fail("invalid participants reached metadata block")
                            registry.resolve.assert_not_called()
                            world_cas.assert_not_awaited()
                            player_cas.assert_not_awaited()
        run_async(check())

    def test_service_appends_metadata_from_pinned_parents_before_cas(self):
        from app.application.patch.registry.sectionRegistry import SectionRegistry
        from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
        from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
        from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation
        from tests.snapshotCore.support.fixtures import STAMP

        async def check():
            async with live_database() as bundle, live_database(bundle[0].path, seed=False) as peer:
                _, commits, world, players, history, operations = bundle
                await live_started(bundle)
                _, prior = await live_tick(bundle)
                expected = prior.committed.publication
                parent = prior.committed.player_snapshots[0]
                snapshot = expected.snapshot_head.model_copy(update={"snapshot_id": "next-world"})
                player = parent.model_copy(update={"snapshot_id": "next-player"})
                service = SnapshotAttemptSteps(registry := SectionRegistry(FakeSectionRefused), world, players, history,
                    publication_binding=operations.result_binding, operations=operations, request_codec=mock_request_codec(registry))
                request = attempt_request("next", expected,
                    (PlayerHeadExpectation(player_uid=parent.player_uid, expected_head=parent),))
                await operations.claim_publication(OperationKind.SNAPSHOT_APPLY, "next", "w1", "a"*64, "b"*64)
                async with commits.transaction("next") as scope:
                    validation = await service._validation.validate(request, scope=scope.read_scope, resolved_dependencies=())
                    bases = await service._bases.load(validation, reader=SnapshotAttemptMetadataReader(history, scope.read_scope))
                    async with service._apply_to_target(scope, validation, request.sections, snapshot, (player,),
                            bases=bases, request=request) as (ctx, receipts):
                        await service._append_metadata(ctx, 2, STAMP, receipts, bases=bases)
                for ref, pinned in ((snapshot, expected.snapshot_head), (player, parent)):
                    envelope = await peer[4].read(ref)
                    self.assertEqual((envelope.parent, envelope.turn_id, envelope.operation_id), (pinned, 2, "next"))
                self.assertEqual(await peer[2].read("w1"), ctx.next_publication)
                self.assertEqual(await peer[3].read(parent.player_uid), player)
        run_async(check())

    def test_metadata_handoff_and_heads_share_outer_transaction(self):
        from app.application.patch.registry.sectionRegistry import SectionRegistry
        from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
        from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
        from app.dataModel.artifacts.lifecycle.holders import OperationHolder, SnapshotHolder
        from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation
        from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef, WorldSnapshotRef
        from tests.snapshotCore.support.artifactFixtures import adapters, close_preparation, descriptor, preparing, sealed
        from tests.snapshotCore.support.fixtures import STAMP

        async def check():
            async with live_database() as bundle, live_database(bundle[0].path, seed=False) as peer:
                _, commits, world, players, history, operations = bundle
                expected = await live_started(bundle)
                catalog, holders = adapters(bundle)
                _, peer_holders = adapters(peer)
                lease = await preparing(bundle)
                a, b, leftover = (descriptor(n) for n in ("world", "player", "leftover"))
                for ref in (a, b, leftover):
                    await sealed(bundle, catalog, lease, ref)
                await close_preparation(bundle, lease, ready=True)
                owner = await operations.claim_publication(OperationKind.SNAPSHOT_APPLY, lease.operation_id,
                                                          lease.world_uid, lease.preparation_fingerprint, "b"*64)
                snapshot = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="new-world")
                player = PlayerSnapshotRef(player_uid="p1", snapshot_id="new-player")
                head = PlayerHeadExpectation(player_uid="p1", expected_head=None)
                service = SnapshotAttemptSteps(registry := SectionRegistry(FakeSectionRefused), world, players, history,
                    publication_binding=operations.result_binding, operations=operations, request_codec=mock_request_codec(registry))
                request = attempt_request(lease.operation_id, expected, (head,))

                async def publish():
                    async with commits.transaction(lease.operation_id) as scope:
                        validation = await service._validation.validate(request, scope=scope.read_scope, resolved_dependencies=())
                        bases = await service._bases.load(validation, reader=SnapshotAttemptMetadataReader(history, scope.read_scope))
                        async with service._apply_to_target(scope, validation, request.sections, snapshot, (player,),
                                bases=bases, request=request) as (ctx, receipts):
                            receipts = (SectionApplyReceipt(section_key="test.holds", changed=(), states=(),
                                history=tuple(SectionHistoryRetention(history=SectionHistoryRef(snapshot=dest,
                                    section_key="test.holds", format_version=1), artifacts=(artifact,))
                                    for dest, artifact in ((snapshot, a), (player, b)))),)
                            await service._append_metadata_and_handoff(ctx, 1, STAMP, receipts, bases=bases,
                                holders=holders, lease=owner.lease)
                    return ctx.next_publication

                async def assert_rolled_back():
                    self.assertEqual(await peer[2].read("w1"), expected)
                    self.assertIsNone(await peer[3].read("p1"))
                    for ref in (snapshot, player):
                        self.assertIsNone(await peer[4].read(ref))
                    for ref in (a, b, leftover):
                        self.assertEqual(await peer_holders.holders(ref), (OperationHolder(lease=lease),))

                from app.application.publication.errors import PublicationInfrastructureError
                with patch.object(holders, "read_operation_held", side_effect=PublicationInfrastructureError("lookup fault")), \
                        patch.object(world, "compare_append", wraps=world.compare_append) as cas:
                    with self.assertRaisesRegex(PublicationInfrastructureError, "lookup fault"):
                        await publish()
                    cas.assert_not_called()
                await assert_rolled_back()
                cancelled = asyncio.CancelledError()

                async def cancel_player_cas(scope, expected_head, next_player, operation_id):
                    self.assertEqual((expected_head, next_player, operation_id), (head, player, lease.operation_id))
                    self.assertEqual((await world.read("w1", scope=scope.read_scope)).snapshot_head, snapshot)
                    async with holders._scopes.bind(scope):
                        for ref, destination in ((a, snapshot), (b, player)):
                            self.assertEqual(await holders.holders(ref), (SnapshotHolder(snapshot=destination),))
                    raise cancelled

                with patch.object(players, "compare_append", side_effect=cancel_player_cas):
                    with self.assertRaises(asyncio.CancelledError) as caught:
                        await publish()
                    self.assertIs(caught.exception, cancelled)
                await assert_rolled_back()
                target = await publish()
                self.assertEqual(await peer[2].read("w1"), target)
                self.assertEqual(await peer[3].read("p1"), player)
                for ref, destination in ((a, snapshot), (b, player)):
                    self.assertEqual(retention_closure(await peer[4].read(destination)), (ref,))
                self.assertEqual(await peer_holders.holders(a), (SnapshotHolder(snapshot=snapshot),))
                self.assertEqual(await peer_holders.holders(b), (SnapshotHolder(snapshot=player),))
                self.assertEqual(await peer_holders.holders(leftover), (OperationHolder(lease=lease),))
        run_async(check())

    def test_missing_bases_stop_loader_and_pure_builder_retains_independent_diagnostics(self):
        from app.application.publication.errors import PublicationInfrastructureError
        from app.application.patch.registry.sectionRegistry import SectionRegistry
        from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
        from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
        from app.application.worldSnapshot.service.snapshotMetadataBuilder import SnapshotMetadataBuilder, SnapshotMetadataFailure
        from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef, PlayerSnapshotRef
        from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation
        from tests.snapshotCore.support.fixtures import STAMP

        async def check():
            async with live_database() as bundle:
                _, commits, world, players, history, operations = bundle
                active = await live_started(bundle)
                old = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="old")
                new = old.model_copy(update={"snapshot_id": "new"})
                player = PlayerSnapshotRef(player_uid="p1", snapshot_id="p-new")
                expected = active.model_copy(update={"snapshot_head": old})
                target = active.model_copy(update={"snapshot_head": new, "publication_id": "q"})
                service = SnapshotAttemptSteps(registry := SectionRegistry(FakeSectionRefused), world, players, history,
                    publication_binding=operations.result_binding, operations=operations, request_codec=mock_request_codec(registry))
                entry = SectionHistoryRetention(history=SectionHistoryRef(snapshot=old, section_key="a",
                    format_version=1), artifacts=())
                a = SectionApplyReceipt(section_key="a", changed=(), states=(), history=(entry,))
                a = a.model_copy(update={"history": (entry.model_copy(update={"artifacts": (None,)}).model_dump(),)})
                b = SectionApplyReceipt(section_key="b", states=(), history=(),
                    changed=(PatchRef(operation_id="foreign", section_key="b", ordinal=0),))
                for player_parent in (None, player.model_copy(update={"snapshot_id": "p-old"})):
                    heads = (PlayerHeadExpectation(player_uid="p1", expected_head=player_parent),)
                    request = attempt_request("candidate", expected, heads)
                    async with commits.transaction("candidate") as scope:
                        validation = await service._validation.validate(request, scope=scope.read_scope, resolved_dependencies=())
                        with self.assertRaises(PublicationInfrastructureError) as caught:
                            await service._bases.load(validation, reader=SnapshotAttemptMetadataReader(history, scope.read_scope))
                        self.assertEqual([(i.snapshot, i.player_index) for i in caught.exception.args[0]],
                            [(old, None)] + ([(player_parent, 0)] if player_parent else []))
                        context = SnapshotApplyContext(validation, new, (player,), scope, target)
                        with self.assertRaises(SnapshotMetadataFailure) as malformed:
                            SnapshotMetadataBuilder.build(context, 2, STAMP, (a, b), {})
                        diagnostics = malformed.exception.diagnostics
                        self.assertEqual([i.details.expected for i in diagnostics[:2 if player_parent else 1]],
                            [old] + ([player_parent] if player_parent else []))
                        self.assertEqual(diagnostics[-1].details.patch_ref, b.changed[0])
                        self.assertEqual(diagnostics[-1].details.expected_operation_id, validation.operation_id)
                        self.assertEqual([i.code.removeprefix("snapshot.metadata.") for i in diagnostics],
                            ["missing_base"] * (2 if player_parent else 1) +
                            ["invalid_receipt", "foreign_history", "foreign_operation"])
                        self.assertEqual([i.diagnostic_path for i in diagnostics[-3:]], [
                            ("receipts", 0, "history", 0, "artifacts", 0),
                            ("receipts", 0, "history", 0, "history", "snapshot"),
                            ("receipts", 1, "changed", 0, "operation_id")])
                        self.assertIsNone(await history.read(new, scope=scope.read_scope))
        run_async(check())
