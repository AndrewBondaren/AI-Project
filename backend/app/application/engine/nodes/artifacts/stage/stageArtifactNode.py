"""One authorized staging call; owning infrastructure failures propagate."""
from dataclasses import dataclass, field
from pydantic import BaseModel
from app.application.artifacts.staging.artifactOpenPipeline import ArtifactStageOpenPipeline
from app.application.artifacts.staging.stageAttemptErrors import (
    ArtifactStageInputRejected, StageBindingRejected, ArtifactStageAdmissionRejected,
)
from app.application.artifacts.lifecycle.leaseErrors import ArtifactLeaseRefused
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.dataModel.engine.dag.artifacts.stageArtifact import StageInput, StageArtifactOutput, StageArtifactError


@dataclass(frozen=True, kw_only=True)
class StageArtifactNode[C: bytes | BaseModel](PythonNode[StageInput[C], StageArtifactOutput, StageArtifactError]):
    pipeline: ArtifactStageOpenPipeline[C] = field(repr=False, compare=False)
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> StageInput[C]:
        raise RuntimeError("stage artifact requires explicit invocation input")

    async def execute(self, input: StageInput[C]) -> StageArtifactOutput:
        try:
            result = await self.pipeline.stage(input.request)
        except (ArtifactStageInputRejected, StageBindingRejected, ArtifactStageAdmissionRejected) as failure:
            raise PythonNodeError(StageArtifactError(error=failure.error)) from failure
        except ArtifactLeaseRefused as failure:
            raise PythonNodeError(StageArtifactError(error=failure.failure)) from failure
        return StageArtifactOutput(value=result)
