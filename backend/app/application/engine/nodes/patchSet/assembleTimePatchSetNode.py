"""One public assembly call for the closed Time binding."""
from dataclasses import dataclass, field
from typing import Never
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.patch.contracts.assembly import IPatchSetAssembly
from app.composition.snapshotTime.contracts import TimePatchSet, TimePatchSetAssemblyInput
from app.composition.snapshotTime.nodeContracts import TimeAssemblePatchSetOutput
from app.dataModel.engine.dag.identity import NodeId


@dataclass(frozen=True, kw_only=True)
class AssembleTimePatchSetNode(PythonNode[TimePatchSetAssemblyInput, TimeAssemblePatchSetOutput, Never]):
    id: NodeId = NodeId("engine.patch.time.assemble_patch_set")
    skip_on_replan: bool = False
    assembler: IPatchSetAssembly[TimePatchSetAssemblyInput, TimePatchSet] = field(repr=False, compare=False)

    async def prepare_input(self, view: DAGReadView) -> TimePatchSetAssemblyInput:
        raise RuntimeError("Time assembly requires explicit invocation input")

    async def execute(self, input: TimePatchSetAssemblyInput) -> TimeAssemblePatchSetOutput:
        return TimeAssemblePatchSetOutput(value=self.assembler.assemble(input))
