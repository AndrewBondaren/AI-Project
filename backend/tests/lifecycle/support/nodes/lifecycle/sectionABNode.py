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
class SectionABNode(PythonNode[c.SectionNodeInputAB, c.SectionNodeOutputAB, Never]):
    id: NodeId = NodeId("engine.lifecycle.prepare_section")
    ready_input: c.SectionNodeInputAB
    pipeline: ILifecycleSectionPipelineOpenPipeline[m.PrepareLifecycleSectionAB, m.LifecycleSectionAB]

    async def prepare_input(self, view: DAGReadView) -> c.SectionNodeInputAB:
        return self.ready_input

    async def execute(self, input: c.SectionNodeInputAB) -> c.SectionNodeOutputAB:
        if type(input) is not c.SectionNodeInputAB:
            raise TypeError("wrong concrete node input")
        admitted = c.SectionNodeInputAB.model_validate(input, strict=True)
        return c.SectionNodeOutputAB(value=self.pipeline.prepare_section(admitted.request))
