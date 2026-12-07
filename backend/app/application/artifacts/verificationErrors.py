"""Owning availability carriers, distinct from IO and invariant failures."""
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.verification import ArtifactVerificationCode, ArtifactVerificationFailure


class ArtifactContentUnavailable(PublicationInfrastructureError):
    def __init__(self, ref: ArtifactRef, code: ArtifactVerificationCode) -> None:
        self.ref = ArtifactRef.model_validate(ref, strict=True)
        if type(code) is not ArtifactVerificationCode or code not in (
                ArtifactVerificationCode.UNSUPPORTED_FORMAT, ArtifactVerificationCode.MISSING_CONTENT,
                ArtifactVerificationCode.CORRUPT_CONTENT):
            raise TypeError("expected a content verification code")
        self.code = code
        super().__init__(code.value)


class ArtifactVerificationUnavailable(Exception):
    def __init__(self, failure: ArtifactVerificationFailure) -> None:
        self.failure = ArtifactVerificationFailure.model_validate(failure, strict=True)
        super().__init__(failure.code.value)
