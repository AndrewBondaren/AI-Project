"""Journal binding conflicts and the boundary of the existing terminal reader."""

import json
import unittest
from dataclasses import replace
from typing import assert_type
from unittest.mock import patch

from pydantic import ValidationError

from app.application.publication.errors import OperationBindingMismatchError, PublicationInfrastructureError
from app.application.publication.service.operationLedger import OperationLedger
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.application.worldSnapshot.service.snapshotPublicationAdmission import SnapshotPublicationAdmission
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationOwner, PublicationTerminal
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind, OperationPhase
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancellationReason, OperationCancelled
from app.dataModel.publication.journalOperationKind import CaptureOperationKind
from app.dataModel.publication.operationBindingMismatch import OperationBindingMismatch
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.db.models.snapshotCore.operationRows import (
    PublicationOperationEventRow, PublicationOperationRow, PublicationOutcomeRow, PublicationRequestRow,
)
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from tests.snapshotCore.support.artifactFixtures import adapters
from tests.snapshotCore.support.diagnostics import target_issue
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult


def _conflict(kind: OperationKind, *, capture_requested: bool) -> OperationBindingMismatch:
    return OperationBindingMismatch(
        operation_id="op", requested_world_uid="w1", stored_world_uid="w1",
        requested_kind=CaptureOperationKind.SOURCE_CAPTURE if capture_requested else kind,
        stored_kind=kind if capture_requested else CaptureOperationKind.SOURCE_CAPTURE,
        requested_preparation_fingerprint="a" * 64, stored_preparation_fingerprint="a" * 64,
        requested_request_fingerprint="b" * 64, stored_request_fingerprint="b" * 64,
    )


class JournalKindTests(unittest.TestCase):
    def test_closed_kinds_and_exact_equality_after_json(self) -> None:
        self.assertEqual(tuple(OperationKind), (OperationKind.SNAPSHOT_APPLY, OperationKind.PACK_ACTIVATION,
                                                OperationKind.GAMEPLAY_START))
        for kind in OperationKind:
            for requested in (False, True):
                with self.subTest(kind=kind, capture_requested=requested):
                    facts = _conflict(kind, capture_requested=requested)
                    wire = facts.model_dump_json()
                    restored = OperationBindingMismatch.model_validate_json(wire, strict=True)
                    carried = OperationBindingMismatchError(restored).mismatch
                    assert_type(carried.requested_kind, OperationKind | CaptureOperationKind)
                    assert_type(carried.stored_kind, OperationKind | CaptureOperationKind)
                    self.assertEqual(carried, facts)
                    self.assertIs(carried.stored_kind if requested else carried.requested_kind, kind)
                    self.assertIs(carried.requested_kind if requested else carried.stored_kind,
                                  CaptureOperationKind.SOURCE_CAPTURE)
                    data = json.loads(wire)
                    self.assertEqual(data["requested_kind" if requested else "stored_kind"], "source_capture")
                    data["requested_kind"] = data["stored_kind"]
                    for stored in ("b" * 64, None):
                        data["stored_request_fingerprint"] = stored
                        with self.assertRaisesRegex(ValidationError, "immutable bindings do not differ"):
                            OperationBindingMismatch.model_validate_json(json.dumps(data), strict=True)
                    for field in ("requested_kind", "stored_kind"):
                        with self.assertRaises(ValidationError) as caught:
                            OperationBindingMismatch.model_validate_json(
                                json.dumps({**json.loads(wire), field: "unknown"}), strict=True)
                        self.assertEqual({issue["loc"][0] for issue in caught.exception.errors()}, {field})

    def test_equal_capture_strings_and_distinct_request(self) -> None:
        original = _conflict(OperationKind.SNAPSHOT_APPLY, capture_requested=True)
        # Exercise value equality even when a raw wire string bypasses field validation.
        equal = original.model_copy(update={"stored_kind": CaptureOperationKind.SOURCE_CAPTURE.value})
        self.assertIsNot(equal.requested_kind, equal.stored_kind)
        validate = equal.actual_mismatch
        assert callable(validate)
        with self.assertRaisesRegex(ValueError, "immutable bindings do not differ"):
            validate()
        data = original.model_dump()
        data["stored_kind"] = CaptureOperationKind.SOURCE_CAPTURE
        with self.assertRaisesRegex(ValidationError, "immutable bindings do not differ"):
            OperationBindingMismatch.model_validate(data, strict=True)
        data["stored_request_fingerprint"] = "c" * 64
        facts = OperationBindingMismatch.model_validate(data, strict=True)
        self.assertEqual(OperationBindingMismatch.model_validate_json(facts.model_dump_json()), facts)

    def test_snapshot_accepts_only_its_own_requested_kind(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                operations = bundle[-1]
                admission = SnapshotPublicationAdmission(operations.result_binding, operations)
                for requested in (False, True):
                    facts = _conflict(OperationKind.SNAPSHOT_APPLY, capture_requested=requested)
                    error = OperationBindingMismatchError(OperationBindingMismatch.model_validate_json(
                        facts.model_dump_json(), strict=True))
                    with patch.object(operations, "claim_publication", side_effect=error):
                        if requested:
                            with self.assertRaises(PublicationInfrastructureError) as caught:
                                await admission.claim("op", "w1", "a" * 64, "b" * 64)
                            self.assertIs(caught.exception.__cause__, error)
                        else:
                            result = await admission.claim("op", "w1", "a" * 64, "b" * 64)
                            assert isinstance(result, SnapshotTestResult)
                            self.assertIs(result.category, SnapshotApplyOutcomeKind.REJECTED)
                            self.assertEqual(result.diagnostics[0].code, SnapshotApplyCode.OPERATION_BINDING_MISMATCH)
                self.assertIsNone(await operations.read("op"))
        run_async(check())

    def test_capture_cannot_create_a_lease_or_claim(self) -> None:
        lease = dict(operation_id="op", world_uid="w1", kind=CaptureOperationKind.SOURCE_CAPTURE,
                     preparation_fingerprint="a" * 64, fence=1)
        wire = json.dumps(lease)
        with self.assertRaises(ValidationError):
            OperationLeaseRef.model_validate(lease, strict=True)
        with self.assertRaises(ValidationError):
            OperationLeaseRef.model_validate_json(wire, strict=True)

        async def check() -> None:
            async with live_database() as bundle:
                operations = bundle[-1]
                with patch.object(operations._commits, "transaction") as transaction:
                    with self.assertRaises(ValidationError):
                        await operations.claim_publication(json.loads(wire)["kind"], "op", "w1", "a" * 64, "b" * 64)
                    transaction.assert_not_called()
        run_async(check())

    def test_pack_refusal_replays_and_corruption_precedes_conflict(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                operations = bundle[-1]
                owner = await operations.claim_publication(OperationKind.PACK_ACTIVATION, "op", "w1", "a"*64, "b"*64)
                assert isinstance(owner, PublicationOwner)
                refusal = SnapshotTestResult(category=SnapshotApplyOutcomeKind.REJECTED, operation_id="op",
                    request_fingerprint="b"*64, committed=None, diagnostics=(target_issue("refused"),))
                await operations.record_refusal(owner, refusal)
                replay = await operations.claim_publication(OperationKind.PACK_ACTIVATION, "op", "w1", "a"*64, "b"*64)
                assert isinstance(replay, PublicationTerminal)
                self.assertEqual(replay.record.terminal, refusal)
                with self.assertRaises(OperationBindingMismatchError) as error:
                    await operations.claim_publication(OperationKind.GAMEPLAY_START, "op", "w1", "a"*64, "b"*64)
                self.assertIs(error.exception.mismatch.stored_kind, OperationKind.PACK_ACTIVATION)
                with patch.object(operations._evidence, "check", side_effect=PublicationInfrastructureError):
                    with self.assertRaises(PublicationInfrastructureError):
                        await operations.claim_publication(OperationKind.GAMEPLAY_START, "op", "w1", "a"*64, "b"*64)
                self.assertEqual(await operations.read("op"), replay.record)
        run_async(check())

    def test_missing_request_after_claim_blocks_recovery_rebinding_and_replay(self) -> None:
        async def check() -> None:
            async with live_database(":memory:") as bundle:
                commits, operations = bundle[1], bundle[-1]
                access = operations._access
                read = access.one_row
                kind = OperationKind.PACK_ACTIVATION
                prep, original, changed = "a" * 64, "b" * 64, "c" * 64

                async def missing_request[T](scope: CommitReadScope | CommitScope, model: type[T],
                                             sql: str, values: tuple[object, ...] = ()) -> T | None:
                    if model is PublicationRequestRow:
                        return None
                    return await read(scope, model, sql, values)

                async def assert_corrupt(op: str, phase: OperationPhase) -> None:
                    before = await operations.read(op)
                    assert before is not None
                    self.assertIs(before.phase, phase)
                    self.assertEqual(before.publication_fingerprint, original)
                    with (patch.object(access, "one_row", new=missing_request),
                          patch.object(access, "insert") as insert,
                          patch.object(operations._artifacts, "read", wraps=operations._artifacts.read) as artifacts):
                        with self.subTest(op=op, phase=phase, action="read"):
                            with self.assertRaisesRegex(PublicationInfrastructureError, "missing publication binding"):
                                await operations.read(op)
                        for requested, fingerprint in ((OperationKind.GAMEPLAY_START, original),
                                                       (kind, changed), (kind, original)):
                            with self.subTest(op=op, phase=phase, requested=requested, fingerprint=fingerprint):
                                with self.assertRaisesRegex(PublicationInfrastructureError, "missing publication binding"):
                                    await operations.claim_publication(requested, op, "w1", prep, fingerprint)
                        insert.assert_not_awaited()
                        artifacts.assert_not_awaited()
                    self.assertEqual(await operations.read(op), before)

                async def transition(op: str, phase: OperationPhase, fence: int) -> None:
                    async with commits.transaction(op) as scope:
                        previous = await operations._event(op, scope)
                        await access.insert(scope, PublicationOperationEventRow(
                            f"{op}-{phase.value}", op, previous.event_id, previous.event_seq + 1, phase.value, fence))

                for op in ("direct", "recovery"):
                    await operations.claim_publication(kind, op, "w1", prep, original)
                    if op == "recovery":
                        await transition(op, OperationPhase.RECOVERY_REQUIRED, 1)
                        await assert_corrupt(op, OperationPhase.RECOVERY_REQUIRED)
                    await transition(op, OperationPhase.READY, 2)
                    await assert_corrupt(op, OperationPhase.READY)
                    with self.assertRaises(OperationBindingMismatchError):
                        await operations.claim_publication(kind, op, "w1", prep, changed)
                    resumed = await operations.claim_publication(kind, op, "w1", prep, original)
                    assert isinstance(resumed, PublicationOwner)
                    self.assertEqual(resumed.lease.fence, 2)

                for op in ("cancel", "cancel-recovery", "cancel-resumed"):
                    await operations.claim_publication(kind, op, "w1", prep, original)
                    if op == "cancel-recovery":
                        await transition(op, OperationPhase.RECOVERY_REQUIRED, 1)
                    if op == "cancel-resumed":
                        await transition(op, OperationPhase.READY, 2)
                    async with commits.transaction(op) as scope:
                        await operations.record_terminal(scope, OperationCancelled(
                            operation_id=op, reason=OperationCancellationReason.REQUESTED))
                    await assert_corrupt(op, OperationPhase.TERMINAL)
        run_async(check())

    def test_journal_header_precedes_legacy_decoder_and_artifact_access(self) -> None:
        async def check() -> None:
            async with live_database() as bundle:
                await live_started(bundle)
                operations = bundle[-1]
                catalog, _ = adapters(bundle)
                leases = SqliteArtifactLeases(catalog._scopes, operations, operations._artifacts,
                    stage_drain=SqliteStageExecutionDrain(catalog._scopes.access))
                ledger = OperationLedger(operations, leases)
                admission = SnapshotPublicationAdmission(operations.result_binding, operations)
                before = await ledger.read("start")
                assert before is not None
                assert_type(before.kind, OperationKind)
                read = operations._access.one_row
                missing: type[object] | None = None
                invalid_phase = False

                # Substitute only returned rows. The database and its constraints stay intact.
                async def observe(scope: CommitReadScope | CommitScope, model: type[object], sql: str,
                                  values: tuple[object, ...]) -> object | None:
                    row = await read(scope, model, sql, values)
                    if model is missing:
                        return None
                    if invalid_phase and isinstance(row, PublicationOperationEventRow):
                        return replace(row, phase="preparing")
                    if isinstance(row, PublicationOperationRow):
                        return replace(row, kind=kind)
                    if isinstance(row, PublicationOutcomeRow):
                        return replace(row, outcome_kind=tag, outcome_checksum=checksum or row.outcome_checksum)
                    return row

                capture = CaptureOperationKind.SOURCE_CAPTURE.value
                with (patch.object(operations._access, "one_row", side_effect=observe),
                      patch.object(operations._access, "insert") as insert,
                      patch.object(operations._codec, "decode") as decode,
                      patch.object(operations._artifacts, "read") as artifacts):
                    for kind, tag, checksum, reason in (
                        ("unknown", "gameplay_start", None, "unknown stored enum"),
                        ("pack_activation", "gameplay_start", None, "publication operation and outcome disagree"),
                        ("gameplay_start", capture, None, "capture operation and outcome disagree"),
                        (capture, "gameplay_start", None, "capture operation and outcome disagree"),
                        (capture, capture, "0"*64, "checksum mismatch"),
                        (capture, capture, None, "capture terminal verification unavailable"),
                    ):
                        with self.subTest(kind=kind, tag=tag, reason=reason):
                            for call in (
                                lambda: ledger.read("start"),
                                lambda: admission.claim("start", "w1", "a"*64, "b"*64),
                                lambda: leases.open_operation("start", "w1", OperationKind.GAMEPLAY_START, "a"*64),
                                lambda: leases.recover("start"),
                                lambda: leases.cancel("start", 1),
                            ):
                                with self.assertRaisesRegex(PublicationInfrastructureError, reason):
                                    await call()
                    kind, tag, checksum = capture, capture, None
                    for missing, invalid_phase, reason in (
                        (PublicationRequestRow, False, "missing publication binding"),
                        (PublicationOutcomeRow, False, "phase and outcome disagree"),
                        (None, True, "invalid capture lifecycle"),
                    ):
                        with self.assertRaisesRegex(PublicationInfrastructureError, reason):
                            await ledger.read("start")
                    decode.assert_not_called()
                    artifacts.assert_not_awaited()
                    insert.assert_not_awaited()
                self.assertEqual(await ledger.read("start"), before)
        run_async(check())
