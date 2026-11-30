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
class ReplaceBNode(PythonNode[c.ReplaceNodeInputB, c.ReplaceNodeOutputB, Never]):
    id: NodeId = NodeId("engine.lifecycle.test_b.prepare_replacement")
    ready_input: c.ReplaceNodeInputB
    pipeline: ILifecycleReplacementPipelineOpenPipeline[m.ReplaceRequestB, m.ReplaceB]

    async def prepare_input(self, view: DAGReadView) -> c.ReplaceNodeInputB:
        return self.ready_input

    async def execute(self, input: c.ReplaceNodeInputB) -> c.ReplaceNodeOutputB:
        if type(input) is not c.ReplaceNodeInputB:
            raise TypeError("wrong concrete node input")
        admitted = c.ReplaceNodeInputB.model_validate(input, strict=True)
        return c.ReplaceNodeOutputB(value=self.pipeline.prepare_replacement(admitted.request))
