"""Public apply returns only after confirmed publication or durable refusal."""
from pydantic import BaseModel
from app.application.artifacts.contracts.holderPort import IArtifactHolders
from app.application.publication.errors import PublicationInfrastructureError, UnknownCommitOutcome
from app.application.worldSnapshot.service.snapshotAttemptSteps import SnapshotAttemptSteps
from app.application.worldSnapshot.service.expectedContext import SnapshotExpectedContext
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from app.application.worldSnapshot.service.publishedDependencyResolver import SnapshotPublishedDependencyResolver
from app.application.worldSnapshot.service.snapshotAttemptErrors import _ApplyRefused, _SnapshotValidationRefused, SnapshotCasConflict
from app.application.worldSnapshot.storage.commitStore import IPublicationCommitStore
from app.application.worldSnapshot.logging.snapshotLog import SnapshotLifecycleLog
from app.dataModel.worldSnapshot.events import SnapshotLogActivity, SnapshotLogRecord
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationOwner
from app.dataModel.artifacts.lifecycle.holders import OperationHolder, SnapshotHolder
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult, SnapshotCommitRefs
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
from app.dataModel.worldSnapshot.results.publication import PlayerCasMismatch
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class WorldSnapshotService[S: DomainSection, D: BaseModel, T: SnapshotApplyResult[BaseModel]]:
    def __init__(self, steps: SnapshotAttemptSteps[S, D, T], *, commits: IPublicationCommitStore,
                 holders: IArtifactHolders, verification: SnapshotArtifactVerifier[T],
                 expected_context: SnapshotExpectedContext) -> None:
        self._steps, self._commits, self._holders = steps, commits, holders
        self._verification, self._expected = verification, expected_context
        self._log = SnapshotLifecycleLog()

    async def apply(self, patch_set: PatchSet[S]) -> T:
        steps = self._steps
        request, fingerprint = steps._request_validator.admit(patch_set)
        claim = await steps._admission.claim(request.operation_id, request.world_uid,
            request.preparation_fingerprint, fingerprint)
        if not isinstance(claim, PublicationOwner):
            return claim

        def emit(activity: SnapshotLogActivity, result: T | None = None) -> None:
            committed = None if result is None else result.committed
            self._log.emit(SnapshotLogRecord(activity=activity, operation_id=request.operation_id,
                world_uid=request.world_uid, request_fingerprint=fingerprint, timeline_id=request.timeline_id,
                snapshot_id=None if committed is None else committed.world_snapshot.snapshot_id,
                section_key=None, outcome=None if result is None else result.category))

        try:
            refs = tuple(dict.fromkeys(ref for section in request.sections
                                       for item in section.patches for ref in item.header.artifacts))
            verification_errors = ValidatorAggregationHelper((SnapshotApplyRelationIssue,))
            for ref in refs:
                held = await self._holders.holders(ref)
                operation = OperationHolder(lease=claim.lease)
                holder = operation if operation in held else next(
                    (candidate for candidate in held if isinstance(candidate, SnapshotHolder)), None)
                if holder is None and held:
                    raise PublicationInfrastructureError("artifact protection is outside the registered composition")
                try:
                    await self._verification.verify(ref, operation if holder is None else holder)
                except _SnapshotValidationRefused as error:
                    for issue in error.diagnostics:
                        if not isinstance(issue, SnapshotApplyRelationIssue):
                            raise PublicationInfrastructureError("unexpected artifact verification diagnostic") from error
                        verification_errors.add(issue)
            try:
                async with self._commits.transaction(request.operation_id) as scope:
                    verification_errors.raise_if_any(lambda issues:
                        _SnapshotValidationRefused[BaseModel](Outcome.REJECTED, issues))
                    metadata = SnapshotAttemptMetadataReader(steps._history, scope.read_scope)
                    target = await self._expected.assign(request, scope=scope.read_scope, metadata_reader=metadata)
                    dependencies = await SnapshotPublishedDependencyResolver(metadata).resolve(request)
                    sources = await steps._resolve_section_sources(request, scope=scope.read_scope, metadata=metadata)
                    validation = await steps._validation.validate(request, scope=scope.read_scope,
                        resolved_dependencies=dependencies, section_sources=sources)
                    bases = await steps._bases.load(validation, scope=scope.read_scope, source_bases=metadata.bases)
                    async with steps._apply_to_target(scope, validation, request.sections,
                            target.world_snapshot, target.player_snapshots, bases=bases, request=request) as (context, receipts):
                        await steps._append_metadata_and_handoff(context, request.turn_id, target.created_at,
                            receipts, bases=bases, holders=self._holders, lease=claim.lease)
                    result = steps._publication_binding.result_model(category=Outcome.COMMITTED,
                        operation_id=request.operation_id, request_fingerprint=fingerprint, diagnostics=(),
                        committed=SnapshotCommitRefs(world_snapshot=target.world_snapshot,
                            player_snapshots=target.player_snapshots, publication=context.next_publication))
                    await steps._operations.record_terminal(scope, result)
            except _SnapshotValidationRefused as error:
                result = steps._publication_binding.result_model(category=error.category,
                    operation_id=request.operation_id, request_fingerprint=fingerprint,
                    committed=None, diagnostics=error.diagnostics)
                await steps._operations.record_refusal(claim, result)
            except _ApplyRefused as error:
                result = steps._publication_binding.result_model(category=error.refusal.category,
                    operation_id=request.operation_id, request_fingerprint=fingerprint,
                    committed=None, diagnostics=error.refusal.diagnostics)
                await steps._operations.record_refusal(claim, result)
            except SnapshotCasConflict as error:
                mismatch = error.trace.mismatch
                player = mismatch.expected.player_uid if isinstance(mismatch, PlayerCasMismatch) else None
                result = steps._publication_binding.result_model(category=Outcome.CONFLICT,
                    operation_id=request.operation_id, request_fingerprint=fingerprint, committed=None,
                    diagnostics=(SnapshotApplyRelationIssue(code=SnapshotApplyCode.PLAYER_EXPECTATION_MISMATCH
                        if player is not None else SnapshotApplyCode.WORLD_EXPECTATION_MISMATCH,
                        player_uid=player, section_key=None, artifact=None),))
                await steps._operations.record_refusal(claim, result)
        except UnknownCommitOutcome:
            emit(SnapshotLogActivity.APPLY_OUTCOME_UNKNOWN)
            raise
        except Exception:
            emit(SnapshotLogActivity.APPLY_FAILED)
            raise
        activity = {Outcome.COMMITTED: SnapshotLogActivity.APPLY_COMMITTED,
                    Outcome.REJECTED: SnapshotLogActivity.APPLY_REJECTED,
                    Outcome.CONFLICT: SnapshotLogActivity.APPLY_CONFLICT}[result.category]
        emit(activity, result)
        return result
