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
class EndANode(PythonNode[c.EndNodeInputA, c.EndNodeOutputA, Never]):
    id: NodeId = NodeId("engine.lifecycle.test_a.prepare_end")
    ready_input: c.EndNodeInputA
    pipeline: ILifecycleEndPipelineOpenPipeline[m.EndRequestA, m.EndA]

    async def prepare_input(self, view: DAGReadView) -> c.EndNodeInputA:
        return self.ready_input

    async def execute(self, input: c.EndNodeInputA) -> c.EndNodeOutputA:
        if type(input) is not c.EndNodeInputA:
            raise TypeError("wrong concrete node input")
        admitted = c.EndNodeInputA.model_validate(input, strict=True)
        return c.EndNodeOutputA(value=self.pipeline.prepare_end(admitted.request))
