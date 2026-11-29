"""Expected stage-attempt failures carrying complete owning diagnostics."""

from app.dataModel.artifacts.staging.stageAttempt import (
    ArtifactStageAdmissionFailure, ArtifactStageInputFailure, StageBindingConflict,
)


class StageBindingRejected(ValueError):
    def __init__(self, error: StageBindingConflict) -> None:
        self.error = StageBindingConflict.model_validate(error, strict=True)
        super().__init__(self.error)


class ArtifactStageAdmissionRejected(ValueError):
    def __init__(self, error: ArtifactStageAdmissionFailure) -> None:
        self.error = ArtifactStageAdmissionFailure.model_validate(error, strict=True)
        super().__init__(self.error)


class ArtifactStageInputRejected(ValueError):
    def __init__(self, error: ArtifactStageInputFailure) -> None:
        self.error = ArtifactStageInputFailure.model_validate(error, strict=True)
        super().__init__(self.error)
