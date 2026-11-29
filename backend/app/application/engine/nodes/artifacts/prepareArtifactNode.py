"""One synchronous public preparation call within an async leaf."""
from dataclasses import dataclass, field
from pydantic import BaseModel
from app.application.artifacts.staging.artifactOpenPipeline import ArtifactPrepareStageOpenPipeline
from app.application.artifacts.staging.stageErrors import ArtifactInputRejected
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.dataModel.engine.dag.artifacts.prepareArtifact import PrepareArtifactInput, PrepareArtifactOutput, PrepareArtifactError


@dataclass(frozen=True, kw_only=True)
class PrepareArtifactNode[C: bytes | BaseModel](PythonNode[PrepareArtifactInput[C], PrepareArtifactOutput[C], PrepareArtifactError]):
    pipeline: ArtifactPrepareStageOpenPipeline[C] = field(repr=False, compare=False)
    output_type: type[PrepareArtifactOutput[C]] = field(repr=False, compare=False)
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> PrepareArtifactInput[C]:
        raise RuntimeError("prepare artifact requires explicit invocation input")

    async def execute(self, input: PrepareArtifactInput[C]) -> PrepareArtifactOutput[C]:
        try:
            result = self.pipeline.prepare_stage(input.request)
        except ArtifactInputRejected as failure:
            raise PythonNodeError(PrepareArtifactError(error=failure.error)) from failure
        return self.output_type(value=result)
