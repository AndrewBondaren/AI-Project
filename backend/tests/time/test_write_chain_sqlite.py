"""Executor→real SQLite Time publication; initial state is an explicit fixture."""
import unittest
from unittest.mock import patch
from app.application.engine.nodes.snapshot.applyTimeSnapshotNode import ApplyTimeSnapshotNode
from app.application.engine.nodes.patchSet.assembleTimePatchSetNode import AssembleTimePatchSetNode
from app.composition.snapshotTime.contracts import TimePatchSetAssemblyInput, TimeSnapshotApplyResult
from app.composition.snapshotTime.nodeContracts import TimeWriteChangesInput, TimeWriteChangesOutput
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind, OperationPhase
from app.dataModel.time.changes.advance import PrepareAdvance
from app.dataModel.time.storage.state import PublicationTimeState, TimeClockState, StoredTimeState
from app.dataModel.time.values.duration import TimeDuration
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.db.models.timeStates import TimePublicationRow, TimeSnapshotRow
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from app.application.time.encoding.historyCodec import TimeHistoryCodec
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.time.publicApplyFixture import make_time_apply_graph, TIME_TEST_BINDING
from tests.time.test_public_apply import batch
from tests.time.test_write_chain import run_chain


def explicit_input(publication):
    expected = batch(publication)
    proposal = expected.sections[0].patches[0].proposal
    q = TimePatchSetAssemblyInput(format_version=expected.format_version, operation_id=expected.operation_id,
        preparation_fingerprint=expected.preparation_fingerprint, world_uid=expected.world_uid,
        timeline_id=expected.timeline_id, turn_id=expected.turn_id, expected_world=expected.expected_world,
        expected_players=expected.expected_players, sections=())
    return TimeWriteChangesInput(request=PrepareAdvance(operation_id=proposal.operation_id, base=proposal.base,
        duration=TimeDuration(seconds=1, nanoseconds=0)), assembly_input=q), expected


async def ready(staging, value):
    q = value.assembly_input
    lease = await staging.open_operation(q.operation_id, q.world_uid, OperationKind.SNAPSHOT_APPLY, q.preparation_fingerprint)
    await staging.finish_preparation(lease, ())


class WriteChainSqliteTests(unittest.TestCase):
    def test_commit_history_reopen_exact_replay_same_graph(self):
        async def check():
            async with live_database() as bundle:
                db, commits, world, players, history, _ = bundle
                initial = await live_started(bundle)
                value, expected = explicit_input(initial)
                async with commits.transaction("fixture") as scope:
                    payload = PublicationTimeState(publication=initial, state=TimeClockState(point=value.request.base.point))
                    await world._access.insert(scope, TimePublicationRow(initial.publication_id, payload.model_dump_json()))
                service, operations, staging = make_time_apply_graph(commits, world, players, history)
                self.assertIs(service._verification._staging, staging)
                self.assertIs(service._holders, staging._holders)
                self.assertIs(service._steps._operations, operations)
                self.assertIs(service._commits, commits)
                # Public readiness on the very instance passed to Snapshot verification.
                with patch.object(staging, "open_operation", wraps=staging.open_operation) as opened, patch.object(
                        staging, "finish_preparation", wraps=staging.finish_preparation) as finished:
                    await ready(staging, value)
                    _, graph = await run_chain(value, service)
                    result = TimeWriteChangesOutput.model_validate_json(graph.records[graph.root].terminal_payload()).value
                    self.assertIs(type(result), TimeSnapshotApplyResult)
                    assert isinstance(result, TimeSnapshotApplyResult)
                    self.assertIs(result.category, Outcome.COMMITTED)
                    self.assertEqual(len(graph.records), 6)
                    opened.assert_awaited_once()
                    finished.assert_awaited_once()
                apply_record = next(r for r in graph.records.values() if r.node_id == ApplyTimeSnapshotNode.id)
                assembly_record = next(r for r in graph.records.values() if r.node_id == AssembleTimePatchSetNode.id)
                from app.composition.snapshotTime.nodeContracts import TimeAssemblePatchSetOutput
                assembled = TimeAssemblePatchSetOutput.model_validate_json(assembly_record.terminal_payload()).value
                self.assertEqual(assembled, expected)
                self.assertEqual(apply_record.caller_invocation_id, graph.root)
                assert result.committed is not None
                async with commits.read_scope() as scope:
                    rows = await world._access.all_rows(scope, TimeSnapshotHistoryRow, "SELECT * FROM time_snapshot_history")
                    states = await world._access.all_rows(scope, TimeSnapshotRow, "SELECT * FROM time_snapshot_states")
                self.assertEqual(len(rows), 1)
                self.assertEqual(len(states), 1)
                self.assertEqual(TimeHistoryCodec(TIME_TEST_BINDING.limits).decode(rows[0].payload), expected.sections[0].patches[0])
                self.assertEqual(StoredTimeState.model_validate_json(states[0].payload).state.point,
                    expected.sections[0].patches[0].proposal.interval.end)
                record = await operations.read(value.request.operation_id)
                assert record is not None
                self.assertIs(record.phase, OperationPhase.TERMINAL)
                self.assertEqual(record.terminal, result)
                async with live_database(db.path, seed=False) as reopened:
                    replay, _, replay_staging = make_time_apply_graph(*reopened[1:5])
                    with patch.object(replay_staging, "open_operation", side_effect=AssertionError("repeated open")), patch.object(
                            replay_staging, "finish_preparation", side_effect=AssertionError("repeated finish")):
                        _, replay_graph = await run_chain(value, replay)
                    actual = TimeWriteChangesOutput.model_validate_json(replay_graph.records[replay_graph.root].terminal_payload()).value
                    self.assertEqual(actual, result)
                    self.assertEqual(await reopened[2].read("w1"), result.committed.publication)
                    async with reopened[1].read_scope() as scope:
                        self.assertEqual(await reopened[2]._access.all_rows(scope, TimeSnapshotHistoryRow,
                            "SELECT * FROM time_snapshot_history"), rows)
        run_async(check())
