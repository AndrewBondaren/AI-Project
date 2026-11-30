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
class ReplaceANode(PythonNode[c.ReplaceNodeInputA, c.ReplaceNodeOutputA, Never]):
    id: NodeId = NodeId("engine.lifecycle.test_a.prepare_replacement")
    ready_input: c.ReplaceNodeInputA
    pipeline: ILifecycleReplacementPipelineOpenPipeline[m.ReplaceRequestA, m.ReplaceA]

    async def prepare_input(self, view: DAGReadView) -> c.ReplaceNodeInputA:
        return self.ready_input

    async def execute(self, input: c.ReplaceNodeInputA) -> c.ReplaceNodeOutputA:
        if type(input) is not c.ReplaceNodeInputA:
            raise TypeError("wrong concrete node input")
        admitted = c.ReplaceNodeInputA.model_validate(input, strict=True)
        return c.ReplaceNodeOutputA(value=self.pipeline.prepare_replacement(admitted.request))
