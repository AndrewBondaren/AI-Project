"""Common immutable operation bindings, claims and terminal outcomes; no domain compute."""

from pydantic import BaseModel, TypeAdapter, ValidationError
from app.application.publication.contracts.resultBinding import PublicationResultBinding

from app.application.publication.errors import PublicationInfrastructureError, OperationBindingMismatchError, OperationBusyError
from app.application.artifacts.storage.stageAttemptStore import IStageExecutionDrain
from app.db.repositories.sqlite.artifacts.stageExecutionDrain import SqliteStageExecutionDrain
from app.dataModel.publication.journalOperationKind import CaptureOperationKind, JournalOperationKind
from app.dataModel.publication.operationBindingMismatch import OperationBindingMismatch
from app.application.worldSnapshot.contracts.commitScope import CommitScope, CommitReadScope
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind, OperationPhase
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled, OperationRecord
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationOwner, PublicationBusy, PublicationTerminal, OperationClaim
from app.dataModel.identity.uid import EntityUid
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.dataModel.worldSnapshot.results.publication import PackActivationResult, GameplayStarted
from app.db.models.snapshotCore.operationRows import (
    PublicationOperationRow, PublicationRequestRow, PublicationOperationEventRow, PublicationOutcomeRow,
)
from app.db.repositories.sqlite.snapshotCore.commitScope import SqlitePublicationCommitStore
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.db.repositories.sqlite.shared.validation.rowValues import _UID, _HASH, _values, _wire
from app.ids.deterministicIds import runtime_uid


from app.db.repositories.sqlite.snapshotCore.operations.terminalCodec import StoredTerminalCodec
from app.db.repositories.sqlite.snapshotCore.operations.publicationEvidence import SqlitePublicationEvidence
from app.db.repositories.sqlite.artifacts.operationArtifacts import SqliteOperationArtifacts
from app.db.repositories.sqlite.artifacts.writerClaims import SqliteArtifactWriterClaims


def _journal_kind(value: str) -> JournalOperationKind:
    if value in CaptureOperationKind:
        return _wire(CaptureOperationKind, value)
    return _wire(OperationKind, value)


class SqliteOperationStore[R: SnapshotApplyResult[BaseModel]]:
    def __init__(self, commits: SqlitePublicationCommitStore, access: ScopedSqliteAccess,
                 codec: StoredTerminalCodec[R], evidence: SqlitePublicationEvidence[R],
                 artifacts: SqliteOperationArtifacts, *, record_model: type[OperationRecord[R]],
                 writer_claims: SqliteArtifactWriterClaims, stage_drain: IStageExecutionDrain) -> None:
        if type(stage_drain) is not SqliteStageExecutionDrain or stage_drain.access is not access:
            raise ValueError("operation full-stage drain must share access")
        self._stage_drain: IStageExecutionDrain = stage_drain
        if type(writer_claims) is not SqliteArtifactWriterClaims or writer_claims.access is not access:
            raise ValueError("operation writer-claims reader must share access")
        self._writer_claims = writer_claims
        if record_model is not codec.result_binding.record_model:
            raise ValueError("operation record model differs from codec binding")
        self._record_model = record_model
        if (access.registry is not commits.registry or evidence._commits is not commits
                or evidence._access is not access or artifacts._access is not access):
            raise ValueError("operation dependencies must share one commit coordinator and access")
        self._access, self._registry, self._commits = access, access.registry, commits
        self._codec, self._evidence, self._artifacts = codec, evidence, artifacts

    @property
    def writer_claims(self) -> SqliteArtifactWriterClaims:
        return self._writer_claims

    @property
    def result_binding(self) -> PublicationResultBinding[R]:
        return self._codec.result_binding

    @property
    def record_model(self) -> type[OperationRecord[R]]:
        return self._record_model

    async def _event(self, operation_id: EntityUid, scope: CommitReadScope | CommitScope,
                     *, capture: bool = False) -> PublicationOperationEventRow:
        event, _ = await self._transition(operation_id, scope, capture=capture)
        return event

    async def _transition(self, operation_id: EntityUid, scope: CommitReadScope | CommitScope,
                          *, capture: bool) -> tuple[PublicationOperationEventRow, OperationPhase | None]:
        row = await self._access.one_row(scope, PublicationOperationEventRow,
            "SELECT * FROM publication_operation_events WHERE operation_id=? ORDER BY event_seq DESC LIMIT 1", (operation_id,))
        if row is None:
            raise PublicationInfrastructureError("missing operation lifecycle event")
        _values(uids=(row.event_id, row.operation_id), optional_uids=(row.predecessor_id,), positives=(row.event_seq, row.fence))
        phase = _wire(OperationPhase, row.phase)
        if row.operation_id != operation_id:
            raise PublicationInfrastructureError("event owner mismatch")
        if capture and (phase not in (OperationPhase.APPLYING, OperationPhase.TERMINAL) or row.fence != 1):
            raise PublicationInfrastructureError("invalid capture lifecycle")
        parent_phase: OperationPhase | None = None
        if row.predecessor_id is None:
            if row.event_seq != 1 or row.fence != 1 or phase not in (OperationPhase.PREPARING, OperationPhase.APPLYING):
                raise PublicationInfrastructureError("invalid operation event root")
        else:
            parent = await self._access.one_row(scope, PublicationOperationEventRow, "SELECT * FROM publication_operation_events WHERE event_id=?", (row.predecessor_id,))
            if parent is None:
                raise PublicationInfrastructureError("missing operation predecessor")
            _values(uids=(parent.event_id, parent.operation_id), optional_uids=(parent.predecessor_id,), positives=(parent.event_seq, parent.fence))
            parent_phase = _wire(OperationPhase, parent.phase)
            if capture and (parent_phase is not OperationPhase.APPLYING or parent.predecessor_id is not None
                            or parent.event_seq != 1 or phase is not OperationPhase.TERMINAL):
                raise PublicationInfrastructureError("invalid capture transition")
            if parent.operation_id != operation_id or row.event_seq != parent.event_seq + 1:
                raise PublicationInfrastructureError("operation chain mismatch")
            same_fence = row.fence == parent.fence
            allowed = {
                OperationPhase.PREPARING: (OperationPhase.READY, OperationPhase.TERMINAL),
                OperationPhase.READY: (OperationPhase.APPLYING, OperationPhase.TERMINAL),
                OperationPhase.APPLYING: (OperationPhase.RECOVERY_REQUIRED, OperationPhase.TERMINAL),
                OperationPhase.RECOVERY_REQUIRED: (OperationPhase.TERMINAL,),
                OperationPhase.TERMINAL: (),
            }
            resume = (row.fence == parent.fence + 1 and phase is OperationPhase.READY
                      and parent_phase in (OperationPhase.APPLYING, OperationPhase.RECOVERY_REQUIRED))
            if not ((same_fence and phase in allowed[parent_phase]) or resume):
                raise PublicationInfrastructureError("stored operation phase/fence transition mismatch")
        return row, parent_phase

    async def _load(self, operation_id: EntityUid, scope: CommitReadScope | CommitScope) -> OperationRecord[R] | None:
        row = await self._access.one_row(scope, PublicationOperationRow, "SELECT * FROM publication_operations WHERE operation_id=?", (operation_id,))
        if row is None:
            return None
        _values(uids=(row.operation_id, row.world_uid), hashes=(row.preparation_fingerprint,))
        if row.operation_id != operation_id:
            raise PublicationInfrastructureError("operation owner mismatch")
        kind = _journal_kind(row.kind)
        capture = kind == CaptureOperationKind.SOURCE_CAPTURE
        event, parent_phase = await self._transition(operation_id, scope, capture=capture)
        phase = OperationPhase(event.phase)
        request = await self._access.one_row(scope, PublicationRequestRow, "SELECT * FROM publication_requests WHERE operation_id=?", (operation_id,))
        if request is not None:
            _values(uids=(request.operation_id,), hashes=(request.publication_fingerprint,))
            if request.operation_id != operation_id:
                raise PublicationInfrastructureError("request owner mismatch")
        else:
            # A raised fence proves an earlier claim, even after READY and cancellation.
            claimed = (OperationPhase.APPLYING, OperationPhase.RECOVERY_REQUIRED)
            if capture or event.fence > 1 or phase in claimed or parent_phase in claimed:
                raise PublicationInfrastructureError("missing publication binding")
        terminal = await self._access.one_row(scope, PublicationOutcomeRow, "SELECT * FROM publication_outcomes WHERE operation_id=?", (operation_id,))
        if (phase is OperationPhase.TERMINAL) != (terminal is not None):
            raise PublicationInfrastructureError("operation phase and outcome disagree")
        if terminal is not None:
            if terminal.operation_id != operation_id:
                raise PublicationInfrastructureError("outcome owner mismatch")
            if (terminal.outcome_kind == CaptureOperationKind.SOURCE_CAPTURE.value) != capture:
                raise PublicationInfrastructureError("capture operation and outcome disagree")
            if (terminal.outcome_kind in (OperationKind.PACK_ACTIVATION, OperationKind.GAMEPLAY_START)
                    or terminal.category == SnapshotApplyOutcomeKind.COMMITTED) and terminal.outcome_kind != kind:
                raise PublicationInfrastructureError("publication operation and outcome disagree")
            if terminal.outcome_kind != "cancelled" and request is None:
                raise PublicationInfrastructureError("missing terminal request binding")
        if capture:
            if terminal is None:
                raise PublicationInfrastructureError("unfinished capture outside its transaction")
            self._codec.checked_data(terminal)
            # A valid envelope alone cannot prove a binding conflict.
            raise PublicationInfrastructureError("capture terminal verification unavailable")
        refs = await self._artifacts.read(scope.read_scope if isinstance(scope, CommitScope) else scope, operation_id)
        result = None if terminal is None else self._codec.decode(terminal)
        if isinstance(result, OperationCancelled) and refs:
            raise PublicationInfrastructureError("cancelled operation still has active artifact holds")
        if result is not None:
            await self._evidence.check(scope, result)
        try:
            return self.record_model(operation_id=row.operation_id, world_uid=row.world_uid, kind=kind,
                preparation_fingerprint=row.preparation_fingerprint,
                publication_fingerprint=None if request is None else request.publication_fingerprint,
                phase=phase, fence=event.fence, leased_artifacts=refs, terminal=result)
        except ValidationError as error:
            raise PublicationInfrastructureError("invalid stored operation binding") from error

    async def read(self, operation_id: EntityUid) -> OperationRecord[R] | None:
        operation_id = _UID.validate_python(operation_id, strict=True)
        async with self._commits.read_scope() as scope:
            return await self._load(operation_id, scope)

    async def claim_publication(self, kind: OperationKind, operation_id: EntityUid, world_uid: EntityUid,
                                preparation_fingerprint: RevisionHex, request_fingerprint: RevisionHex) -> OperationClaim[R]:
        kind = TypeAdapter(OperationKind).validate_python(kind, strict=True)
        operation_id = _UID.validate_python(operation_id, strict=True)
        world_uid = _UID.validate_python(world_uid, strict=True)
        preparation_fingerprint = _HASH.validate_python(preparation_fingerprint, strict=True)
        request_fingerprint = _HASH.validate_python(request_fingerprint, strict=True)
        async with self._commits.transaction(operation_id) as scope:
            record = await self._load(operation_id, scope)
            if record is None:
                event_id = _UID.validate_python(runtime_uid(), strict=True)
                await self._access.insert(scope, PublicationOperationRow(operation_id, world_uid, kind.value, preparation_fingerprint))
                await self._access.insert(scope, PublicationRequestRow(operation_id, request_fingerprint))
                await self._access.insert(scope, PublicationOperationEventRow(
                    event_id, operation_id, None, 1, OperationPhase.APPLYING.value, 1))
                fence = 1
            else:
                if (record.world_uid != world_uid or record.kind != kind or record.preparation_fingerprint != preparation_fingerprint
                        or (record.publication_fingerprint is not None and record.publication_fingerprint != request_fingerprint)):
                    raise OperationBindingMismatchError(OperationBindingMismatch(
                        operation_id=operation_id, requested_kind=kind, requested_world_uid=world_uid,
                        requested_preparation_fingerprint=preparation_fingerprint,
                        requested_request_fingerprint=request_fingerprint, stored_kind=record.kind,
                        stored_world_uid=record.world_uid,
                        stored_preparation_fingerprint=record.preparation_fingerprint,
                        stored_request_fingerprint=record.publication_fingerprint))
                if record.phase is OperationPhase.TERMINAL:
                    return PublicationTerminal[self.result_binding.result_model](record=record)
                if record.phase is not OperationPhase.READY:
                    return PublicationBusy[self.result_binding.result_model](record=record)
                if await self._writer_claims.read_active(scope, operation_id):
                    raise OperationBusyError("publication still has local writers")
                await self._stage_drain.assert_drained(scope, operation_id)
                event_id = _UID.validate_python(runtime_uid(), strict=True)
                if record.publication_fingerprint is None:
                    await self._access.insert(scope, PublicationRequestRow(operation_id, request_fingerprint))
                previous = await self._event(operation_id, scope)
                fence = record.fence
                await self._access.insert(scope, PublicationOperationEventRow(event_id,
                    operation_id, previous.event_id, previous.event_seq + 1, OperationPhase.APPLYING.value, fence))
            return PublicationOwner(lease=OperationLeaseRef(operation_id=operation_id, world_uid=world_uid, kind=kind,
                preparation_fingerprint=preparation_fingerprint, fence=fence))

    async def _save(self, scope, outcome):
        operation_id = self._registry.operation_id(scope)
        record = await self._load(operation_id, scope)
        if record is None or outcome.operation_id != operation_id:
            raise ValueError("terminal operation mismatch")
        if record.terminal is not None:
            if record.terminal != outcome:
                raise ValueError("terminal identity cannot be overwritten")
            return
        if isinstance(outcome, OperationCancelled) and record.leased_artifacts:
            raise ValueError("cancellation requires release of operation holds")
        if not isinstance(outcome, OperationCancelled) and record.phase is not OperationPhase.APPLYING:
            raise ValueError("publication outcome requires a claimed applying operation")
        self.record_model.model_validate({**{name: getattr(record, name) for name in self.record_model.model_fields}, "phase": OperationPhase.TERMINAL, "terminal": outcome}, strict=True)
        await self._evidence.check(scope, outcome)
        if await self._writer_claims.read_active(scope, operation_id):
            raise OperationBusyError("terminal requires drained local writers")
        await self._stage_drain.assert_drained(scope, operation_id)
        terminal_row = self._codec.encode(outcome)
        previous = await self._event(operation_id, scope)
        event_id = _UID.validate_python(runtime_uid(), strict=True)
        await self._access.insert(scope, terminal_row)
        await self._access.insert(scope, PublicationOperationEventRow(event_id,
            operation_id, previous.event_id, previous.event_seq + 1, OperationPhase.TERMINAL.value, record.fence))

    async def record_terminal(self, scope: CommitScope, outcome: R | PackActivationResult | GameplayStarted | OperationCancelled) -> None:
        self._registry.check(scope, True)
        if type(outcome) not in (self.result_binding.result_model, PackActivationResult, GameplayStarted, OperationCancelled):
            raise TypeError("terminal must be a typed record")
        outcome = type(outcome).model_validate(outcome, strict=True)
        if isinstance(outcome, SnapshotApplyResult) and outcome.category is not SnapshotApplyOutcomeKind.COMMITTED:
            raise ValueError("record refusal only after confirmed rollback through record_refusal")
        await self._save(scope, outcome)

    async def record_refusal(self, claim: PublicationOwner, outcome: R) -> None:
        claim = PublicationOwner.model_validate(claim, strict=True)
        if type(outcome) is not self.result_binding.result_model:
            raise TypeError("refusal must match current result model")
        outcome = self.result_binding.result_model.model_validate(outcome, strict=True)
        if outcome.category is SnapshotApplyOutcomeKind.COMMITTED:
            raise ValueError("refusal cannot assert a committed outcome")
        async with self._commits.transaction(claim.lease.operation_id) as scope:
            record = await self._load(claim.lease.operation_id, scope)
            if record is None:
                raise ValueError("missing claimed operation")
            lease = OperationLeaseRef(operation_id=record.operation_id, world_uid=record.world_uid,
                kind=record.kind, preparation_fingerprint=record.preparation_fingerprint, fence=record.fence)
            if lease != claim.lease or record.phase not in (OperationPhase.APPLYING, OperationPhase.TERMINAL):
                raise ValueError("stale or unowned operation claim")
            await self._save(scope, outcome)
