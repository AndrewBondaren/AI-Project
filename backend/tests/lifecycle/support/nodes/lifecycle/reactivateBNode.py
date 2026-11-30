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
class ReactivateBNode(PythonNode[c.ReactivateNodeInputB, c.ReactivateNodeOutputB, Never]):
    id: NodeId = NodeId("engine.lifecycle.test_b.prepare_reactivate")
    ready_input: c.ReactivateNodeInputB
    pipeline: ILifecycleReactivatePipelineOpenPipeline[m.ReactivateRequestB, m.ReactivateB]

    async def prepare_input(self, view: DAGReadView) -> c.ReactivateNodeInputB:
        return self.ready_input

    async def execute(self, input: c.ReactivateNodeInputB) -> c.ReactivateNodeOutputB:
        if type(input) is not c.ReactivateNodeInputB:
            raise TypeError("wrong concrete node input")
        admitted = c.ReactivateNodeInputB.model_validate(input, strict=True)
        return c.ReactivateNodeOutputB(value=self.pipeline.prepare_reactivate(admitted.request))
