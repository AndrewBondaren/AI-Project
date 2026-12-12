"""One owning assembly call for the closed mixed binding."""
from dataclasses import dataclass, field
from typing import Never

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.patch.contracts.assembly import IPatchSetAssembly
from app.dataModel.engine.dag.identity import NodeId
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleAssembleOutput, TimeLifecycleAssemblyInput, TimeLifecyclePatchSet


@dataclass(frozen=True, kw_only=True)
class AssembleTimeLifecyclePatchSetNode(PythonNode[TimeLifecycleAssemblyInput, TimeLifecycleAssembleOutput, Never]):
    id: NodeId = NodeId("engine.patch.mock_time_lifecycle.assemble_patch_set")
    skip_on_replan: bool = False
    assembler: IPatchSetAssembly[TimeLifecycleAssemblyInput, TimeLifecyclePatchSet] = field(repr=False, compare=False)

    async def prepare_input(self, view: DAGReadView) -> TimeLifecycleAssemblyInput:
        raise RuntimeError("mixed assembly requires explicit invocation input")

    async def execute(self, input: TimeLifecycleAssemblyInput) -> TimeLifecycleAssembleOutput:
        return TimeLifecycleAssembleOutput(value=self.assembler.assemble(input))
