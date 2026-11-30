"""Nine explicit mock registrations; injected ready inputs and public pipelines."""
from dataclasses import dataclass
from typing import Never
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.dataModel.engine.dag.identity import NodeId
from tests.lifecycle.support import mixedContracts as m
from tests.lifecycle.support import nodeContracts as c
from app.application.lifecycle.changes.createPipelineOpenPipeline import ILifecycleCreatePipelineOpenPipeline
from app.application.lifecycle.changes.replacementPipelineOpenPipeline import ILifecycleReplacementPipelineOpenPipeline
from app.application.lifecycle.changes.endPipelineOpenPipeline import ILifecycleEndPipelineOpenPipeline
from app.application.lifecycle.changes.reactivatePipelineOpenPipeline import ILifecycleReactivatePipelineOpenPipeline
from app.application.lifecycle.publication.sectionPipelineOpenPipeline import ILifecycleSectionPipelineOpenPipeline


@dataclass(frozen=True, kw_only=True)
class EndBNode(PythonNode[c.EndNodeInputB, c.EndNodeOutputB, Never]):
    id: NodeId = NodeId("engine.lifecycle.test_b.prepare_end")
    ready_input: c.EndNodeInputB
    pipeline: ILifecycleEndPipelineOpenPipeline[m.EndRequestB, m.EndB]

    async def prepare_input(self, view: DAGReadView) -> c.EndNodeInputB:
        return self.ready_input

    async def execute(self, input: c.EndNodeInputB) -> c.EndNodeOutputB:
        if type(input) is not c.EndNodeInputB:
            raise TypeError("wrong concrete node input")
        admitted = c.EndNodeInputB.model_validate(input, strict=True)
        return c.EndNodeOutputB(value=self.pipeline.prepare_end(admitted.request))
