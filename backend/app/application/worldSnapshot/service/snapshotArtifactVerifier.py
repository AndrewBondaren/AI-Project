"""Map only the owning verification refusal; preserve all execution failures."""
from pydantic import BaseModel
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.application.artifacts.contracts.stagingPort import IArtifactStaging
from app.application.artifacts.verificationErrors import ArtifactVerificationUnavailable
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.artifacts.verification import ArtifactVerificationFailure
from app.application.worldSnapshot.service.snapshotAttemptErrors import _SnapshotValidationRefused
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.holders import ArtifactHolderRef, VerifiedArtifactRef
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyCode, SnapshotApplyRelationIssue
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind


class SnapshotArtifactVerifier[R: SnapshotApplyResult[BaseModel]]:
    def __init__(self, staging: IArtifactStaging[R]) -> None:
        self._staging = staging

    async def verify(self, ref: ArtifactRef, holder: ArtifactHolderRef) -> VerifiedArtifactRef:
        try:
            return await self._staging.verify(ref, holder)
        except ArtifactVerificationUnavailable as error:
            failure = ArtifactVerificationFailure.model_validate(error.failure, strict=True)
            if failure.ref != ref or failure.holder != holder:
                raise PublicationInfrastructureError("verification refusal addresses another request") from error
            raise _SnapshotValidationRefused[BaseModel](SnapshotApplyOutcomeKind.REJECTED,
                (SnapshotApplyRelationIssue(code=SnapshotApplyCode.ARTIFACT_UNAVAILABLE,
                    section_key=None, player_uid=None, artifact=failure.ref),)) from error
