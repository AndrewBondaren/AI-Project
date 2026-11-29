"""Validated stage-attempt delegation; no physical dispatch or retry."""

from pydantic import TypeAdapter
from app.application.artifacts.storage.stageAttemptStore import IStageAttemptStore
from app.dataModel.artifacts.staging.stageAttempt import StageBeginInput, StageRecoveryInput, StageAttemptResult


class StageAttemptService:
    def __init__(self, attempts: IStageAttemptStore) -> None:
        self._attempts = attempts

    async def begin(self, request: StageBeginInput) -> StageAttemptResult:
        request = StageBeginInput.model_validate(request, strict=True)
        return TypeAdapter(StageAttemptResult).validate_python(await self._attempts.begin(request), strict=True)

    async def recover(self, request: StageRecoveryInput) -> StageAttemptResult:
        request = StageRecoveryInput.model_validate(request, strict=True)
        return TypeAdapter(StageAttemptResult).validate_python(await self._attempts.recover(request), strict=True)
