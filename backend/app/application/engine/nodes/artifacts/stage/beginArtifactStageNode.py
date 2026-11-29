"""One public begin call; no stage dispatch or permit allocation."""
from dataclasses import dataclass, field
from app.application.artifacts.staging.stageAttemptErrors import StageBindingRejected
from app.application.artifacts.staging.stageAttemptService import StageAttemptService
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.dataModel.artifacts.staging.stageAttempt import StageBeginInput
from app.dataModel.engine.dag.artifacts.stageAttemptNode import StageAttemptNodeError, StageAttemptNodeOutput


@dataclass(frozen=True, kw_only=True)
class BeginArtifactStageNode(PythonNode[StageBeginInput, StageAttemptNodeOutput, StageAttemptNodeError]):
    service: StageAttemptService = field(repr=False, compare=False)
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> StageBeginInput:
        raise RuntimeError("begin artifact stage requires explicit invocation input")

    async def execute(self, input: StageBeginInput) -> StageAttemptNodeOutput:
        try:
            result = await self.service.begin(input)
        except StageBindingRejected as failure:
            raise PythonNodeError(StageAttemptNodeError(error=failure.error)) from failure
        return StageAttemptNodeOutput(result=result)
