"""DAG envelopes for the existing Artifacts stage-attempt contract."""
from pydantic import BaseModel, ConfigDict
from app.dataModel.artifacts.staging.stageAttempt import StageAttemptResult, StageBindingConflict
from app.dataModel.engine.dag.errors.nodeError import NodeError


class StageAttemptNodeOutput(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    result: StageAttemptResult


class StageAttemptNodeError(NodeError):
    error: StageBindingConflict
