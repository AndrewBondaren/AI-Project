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
class CreateANode(PythonNode[c.CreateNodeInputA, c.CreateNodeOutputA, Never]):
    id: NodeId = NodeId("engine.lifecycle.test_a.prepare_create")
    ready_input: c.CreateNodeInputA
    pipeline: ILifecycleCreatePipelineOpenPipeline[m.CreateRequestA, m.CreateA]

    async def prepare_input(self, view: DAGReadView) -> c.CreateNodeInputA:
        return self.ready_input

    async def execute(self, input: c.CreateNodeInputA) -> c.CreateNodeOutputA:
        if type(input) is not c.CreateNodeInputA:
            raise TypeError("wrong concrete node input")
        admitted = c.CreateNodeInputA.model_validate(input, strict=True)
        return c.CreateNodeOutputA(value=self.pipeline.prepare_create(admitted.request))
