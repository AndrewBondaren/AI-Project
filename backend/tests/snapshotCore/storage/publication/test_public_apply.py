"""Exercise the public port with real SQLite transaction participants."""
import asyncio
import unittest
from copy import deepcopy
from unittest.mock import patch
from app.application.publication.errors import PublicationInfrastructureError, UnknownCommitOutcome
from app.application.worldSnapshot.errors import SnapshotPublicError, SnapshotSourceResolutionError
from app.application.worldSnapshot.service.publishedDependencyResolver import SnapshotPublishedDependencyResolver
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from tests.snapshotCore.support.publicApply import HandlerMode, compose
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.snapshotCore.support.artifactFixtures import descriptor


class PublicApplyTests(unittest.TestCase):
    def test_real_cas_conflict_rolls_back_before_refusal(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, _ = await compose(bundle, initial)
                compare = bundle[2].compare_append
                async def race(scope, expected, target):
                    stale = deepcopy(expected)
                    object.__setattr__(stale, "publication_id", "stale")
                    return await compare(scope, stale, target)
                with patch.object(bundle[2], "compare_append", side_effect=race), \
                     patch.object(bundle[5], "record_terminal", wraps=bundle[5].record_terminal) as terminal:
                    result = await service.apply(request)
                    self.assertIs(result.category, Outcome.CONFLICT)
                    terminal.assert_not_awaited()
                self.assertEqual(await bundle[2].read("w1"), initial)
                self.assertEqual((await bundle[5].read(request.operation_id)).terminal, result)
        run_async(check())

    def test_unknown_and_cancel_after_commit_never_report_false_success_or_refusal(self):
        async def check(mode):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handlers = await compose(bundle, initial)
                driver = bundle[1].driver
                commit = driver.commit
                async def interrupted(conn):
                    cancelled = await commit(conn)
                    if "apply" in handlers[0].calls:
                        if mode == "unknown":
                            raise OSError("lost commit acknowledgement")
                        return True
                    return cancelled
                with patch.object(driver, "commit", side_effect=interrupted), \
                     patch.object(bundle[5], "record_refusal", wraps=bundle[5].record_refusal) as refusal, \
                     self.assertLogs("app.snapshot", level="DEBUG") as logs:
                    with self.assertRaises(UnknownCommitOutcome if mode == "unknown" else asyncio.CancelledError):
                        await service.apply(request)
                    refusal.assert_not_awaited()
                self.assertNotIn("apply_committed", [record.activity for record in logs.records])
                if mode == "unknown":
                    self.assertIn("apply_outcome_unknown", [record.activity for record in logs.records])
                async with live_database(bundle[0].path, seed=False) as fresh:
                    stored = await fresh[5].read(request.operation_id)
                    self.assertIs(stored.terminal.category, Outcome.COMMITTED)
        for mode in ("unknown", "cancel"):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_success_logging_failure_does_not_change_durable_result(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, _ = await compose(bundle, initial)
                with patch("app.application.worldSnapshot.logging.snapshotLog._LOGGER.log", side_effect=OSError("sink")):
                    result = await service.apply(request)
                self.assertIs(result.category, Outcome.COMMITTED)
                self.assertEqual((await bundle[5].read(request.operation_id)).terminal, result)
        run_async(check())

    def test_commit_and_exact_replay_have_no_second_effect_or_target_read(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handlers = await compose(bundle, initial, source_required=True)
                steps = service._steps
                with (
                    patch.object(service._expected, "assign", wraps=service._expected.assign) as assign,
                    patch("app.application.worldSnapshot.service.worldSnapshotService.SnapshotPublishedDependencyResolver",
                          wraps=SnapshotPublishedDependencyResolver) as dependencies,
                    patch.object(steps, "_resolve_section_sources", wraps=steps._resolve_section_sources) as sources,
                    patch.object(steps._bases, "load", wraps=steps._bases.load) as bases,
                ):
                    result = await service.apply(request)
                    reader = assign.await_args.kwargs["metadata_reader"]
                    self.assertIs(dependencies.call_args.args[0], reader)
                    self.assertIs(sources.await_args.kwargs["metadata"], reader)
                    self.assertIs(bases.await_args.kwargs["reader"], reader)
                self.assertEqual(handlers[0].sources[0].query_publication, initial)
                self.assertIs(result.category, Outcome.COMMITTED)
                self.assertEqual(await bundle[2].read("w1"), result.committed.publication)
                with patch.object(bundle[2], "read", side_effect=AssertionError("replay read")), \
                     patch.object(service._expected, "assign", side_effect=AssertionError("replay guard")), \
                     self.assertLogs("app.snapshot", level="INFO") as logs:
                    self.assertEqual(await service.apply(request), result)
                self.assertEqual([record.activity for record in logs.records], ["operation_recovered"])
                self.assertEqual([handler.calls for handler in handlers], [["validate", "apply"], ["validate", "apply"]])
        run_async(check())

    def test_source_fault_precedes_handlers_and_cancellation_rolls_back_effects(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handlers = await compose(bundle, initial)
                cancelled = asyncio.CancelledError()
                with patch.object(handlers[0], "apply", side_effect=cancelled), \
                     patch.object(bundle[5], "record_refusal", wraps=bundle[5].record_refusal) as refusal:
                    with self.assertRaises(asyncio.CancelledError):
                        await service.apply(request)
                    refusal.assert_not_awaited()
                self.assertEqual(await bundle[2].read("w1"), initial)
                committed_service, committed_request, _ = await compose(bundle, initial, operation="committed")
                result = await committed_service.apply(committed_request)
                source_service, source_request, source_handlers = await compose(bundle, result.committed.publication,
                    operation="next", turn=2, source_required=True)
                with patch.object(bundle[5], "record_refusal", wraps=bundle[5].record_refusal) as refusal:
                    with self.assertRaises(SnapshotSourceResolutionError):
                        await source_service.apply(source_request)
                    refusal.assert_not_awaited()
                self.assertEqual([handler.calls for handler in source_handlers], [[], []])
        run_async(check())

    def test_refusals_rollback_before_terminal_and_receipt_fault_stops_next_apply(self):
        async def check(mode):
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, handlers = await compose(bundle, initial, mode=mode)
                original = bundle[5].record_refusal
                async def record(claim, outcome):
                    self.assertFalse(bundle[0].main_conn.in_transaction)
                    await original(claim, outcome)
                with patch.object(bundle[5], "record_refusal", side_effect=record) as persist, \
                     patch.object(service._steps._bases, "load", wraps=service._steps._bases.load) as bases:
                    if mode is HandlerMode.RECEIPT_FAULT:
                        with self.assertRaises(PublicationInfrastructureError):
                            await service.apply(request)
                        persist.assert_not_awaited()
                    else:
                        result = await service.apply(request)
                        self.assertIs(result.category, Outcome.REJECTED if mode is HandlerMode.VALIDATE_REFUSE else Outcome.CONFLICT)
                        persist.assert_awaited_once()
                    if mode is HandlerMode.VALIDATE_REFUSE:
                        bases.assert_not_awaited()
                self.assertEqual(await bundle[2].read("w1"), initial)
                self.assertNotIn("apply", handlers[1].calls)
                async with bundle[1].read_scope() as scope:
                    rows = await bundle[2]._access.all(scope, "SELECT operation_id FROM publication_operations WHERE operation_id LIKE 'effect-%'", ())
                    self.assertEqual(rows, [])
        for mode in (HandlerMode.VALIDATE_REFUSE, HandlerMode.APPLY_REFUSE, HandlerMode.RECEIPT_FAULT):
            with self.subTest(mode=mode):
                run_async(check(mode))

    def test_artifact_input_is_rejected_before_claim(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                service, request, _ = await compose(bundle, initial)
                object.__setattr__(request.sections[0].patches[0].header, "artifacts", (descriptor(),))
                with patch.object(bundle[5], "claim_publication", side_effect=AssertionError("claim before admission")):
                    with self.assertRaises(SnapshotPublicError):
                        await service.apply(request)
        run_async(check())
