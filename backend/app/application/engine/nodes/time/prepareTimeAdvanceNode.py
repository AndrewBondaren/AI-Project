"""One public advance preparation; time-domain.md, Time caller/DAG binding."""
from dataclasses import dataclass, field
from typing import Never

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.time.changes.advancePipelineOpenPipeline import ITimeAdvancePipelineOpenPipeline
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeAdvanceOutput
from app.dataModel.time.changes.advance import PrepareAdvance


@dataclass(frozen=True, kw_only=True)
class PrepareTimeAdvanceNode(PythonNode[PrepareAdvance, PrepareTimeAdvanceOutput, Never]):
    id: NodeId = NodeId("prepare_time_advance")
    skip_on_replan: bool = False
    pipeline: ITimeAdvancePipelineOpenPipeline = field(repr=False, compare=False)

    async def prepare_input(self, view: DAGReadView) -> PrepareAdvance:
        raise RuntimeError("prepare_time_advance requires explicit invocation input")

    async def execute(self, input: PrepareAdvance) -> PrepareTimeAdvanceOutput:
        return PrepareTimeAdvanceOutput(value=self.pipeline.prepare_advance(input))
