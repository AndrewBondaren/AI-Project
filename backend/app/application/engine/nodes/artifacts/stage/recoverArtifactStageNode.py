"""One public observation/replay call; no recovery or retry policy."""
from dataclasses import dataclass, field
from app.application.artifacts.staging.stageAttemptErrors import StageBindingRejected
from app.application.artifacts.staging.stageAttemptService import StageAttemptService
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.dataModel.artifacts.staging.stageAttempt import StageRecoveryInput
from app.dataModel.engine.dag.artifacts.stageAttemptNode import StageAttemptNodeError, StageAttemptNodeOutput


@dataclass(frozen=True, kw_only=True)
class RecoverArtifactStageNode(PythonNode[StageRecoveryInput, StageAttemptNodeOutput, StageAttemptNodeError]):
    service: StageAttemptService = field(repr=False, compare=False)
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> StageRecoveryInput:
        raise RuntimeError("recover artifact stage requires explicit invocation input")

    async def execute(self, input: StageRecoveryInput) -> StageAttemptNodeOutput:
        try:
            result = await self.service.recover(input)
        except StageBindingRejected as failure:
            raise PythonNodeError(StageAttemptNodeError(error=failure.error)) from failure
        return StageAttemptNodeOutput(result=result)
