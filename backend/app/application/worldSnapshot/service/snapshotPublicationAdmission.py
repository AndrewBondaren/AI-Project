"""Interpret admission and replay for the exact current result."""
from pydantic import BaseModel, TypeAdapter
from app.application.publication.contracts.resultBinding import PublicationResultBinding
from app.application.publication.errors import PublicationInfrastructureError
from app.application.publication.errors import OperationBindingMismatchError, OperationBusyError
from app.application.publication.contracts.operationStore import IOperationStore
from app.application.worldSnapshot.errors import SnapshotOperationCancelledError
from app.dataModel.artifacts.lifecycle.operation.claim import OperationClaim, PublicationOwner, PublicationBusy
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled
from app.dataModel.identity.uid import EntityUid
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.application.worldSnapshot.logging.snapshotLog import SnapshotLifecycleLog
from app.dataModel.worldSnapshot.events import SnapshotLogActivity, SnapshotLogRecord


class SnapshotPublicationAdmission[T: SnapshotApplyResult[BaseModel]]:
    def __init__(self, binding: PublicationResultBinding[T], operations: IOperationStore[T]) -> None:
        self._publication_binding = binding
        self._operations = operations
        self._log = SnapshotLifecycleLog()

    async def claim(self, operation_id: EntityUid,
                                 world_uid: EntityUid, preparation_fingerprint: RevisionHex,
                                 request_fingerprint: RevisionHex) -> PublicationOwner | T:
        """Resolve admission before target reads; the store owns its short transaction."""
        operation_id = TypeAdapter(EntityUid).validate_python(operation_id, strict=True)
        world_uid = TypeAdapter(EntityUid).validate_python(world_uid, strict=True)
        preparation_fingerprint = TypeAdapter(RevisionHex).validate_python(preparation_fingerprint, strict=True)
        request_fingerprint = TypeAdapter(RevisionHex).validate_python(request_fingerprint, strict=True)

        def emit(activity: SnapshotLogActivity, result: T | None = None) -> None:
            committed = None if result is None else result.committed
            self._log.emit(SnapshotLogRecord(activity=activity, operation_id=operation_id,
                world_uid=world_uid, request_fingerprint=request_fingerprint,
                timeline_id=None if committed is None else committed.world_snapshot.timeline_id,
                snapshot_id=None if committed is None else committed.world_snapshot.snapshot_id,
                section_key=None, outcome=None if result is None else result.category))

        try:
            claim = await self._operations.claim_publication(OperationKind.SNAPSHOT_APPLY, operation_id, world_uid,
                                                       preparation_fingerprint, request_fingerprint)
        except OperationBindingMismatchError as error:
            mismatch = error.mismatch
            if (mismatch.operation_id != operation_id or mismatch.requested_kind is not OperationKind.SNAPSHOT_APPLY
                    or mismatch.requested_world_uid != world_uid
                    or mismatch.requested_preparation_fingerprint != preparation_fingerprint
                    or mismatch.requested_request_fingerprint != request_fingerprint):
                raise PublicationInfrastructureError("mismatch carrier describes another request") from error
            result = self._publication_binding.result_model(category=SnapshotApplyOutcomeKind.REJECTED,
                operation_id=operation_id, request_fingerprint=request_fingerprint, committed=None,
                diagnostics=(SnapshotApplyRelationIssue(code=SnapshotApplyCode.OPERATION_BINDING_MISMATCH,
                                                        section_key=None, player_uid=None, artifact=None),))
            emit(SnapshotLogActivity.APPLY_REJECTED, result)
            return result
        claim = TypeAdapter[OperationClaim[T]](OperationClaim[self._publication_binding.result_model]).validate_python(claim, strict=True)
        binding = claim.lease if isinstance(claim, PublicationOwner) else claim.record
        if (binding.operation_id != operation_id or binding.world_uid != world_uid
                or binding.kind is not OperationKind.SNAPSHOT_APPLY
                or binding.preparation_fingerprint != preparation_fingerprint):
            raise PublicationInfrastructureError("claim returned another immutable binding")
        if isinstance(claim, PublicationOwner):
            emit(SnapshotLogActivity.APPLY_STARTED)
            return claim
        record = claim.record
        if record.publication_fingerprint is not None and record.publication_fingerprint != request_fingerprint:
            raise PublicationInfrastructureError("claim returned another request binding")
        if isinstance(claim, PublicationBusy):
            emit(SnapshotLogActivity.OPERATION_BUSY)
            raise OperationBusyError(operation_id)
        if isinstance(record.terminal, OperationCancelled):
            raise SnapshotOperationCancelledError(record.terminal)
        if type(record.terminal) is not self._publication_binding.result_model:
            raise PublicationInfrastructureError("snapshot operation has an unexpected terminal")
        emit(SnapshotLogActivity.OPERATION_RECOVERED, record.terminal)
        return record.terminal
