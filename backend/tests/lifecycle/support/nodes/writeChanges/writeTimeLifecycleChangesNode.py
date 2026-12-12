"""Pass complete Q, P and T through the three declared mixed write CALLs."""
import asyncio
from dataclasses import dataclass
from typing import Never

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.nodeStep import Call, Complete, NodeStep
from app.application.engine.contracts.invocation.resumeEvent import CallCancelled, CallFailure, CallResults, CallRuntimeFailure, CallSuccess, ResumeEvent
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractVersion, NodeId
from app.dataModel.engine.nodes.snapshot.errors import SnapshotOperationCancelledNodeError, SnapshotPublicNodeError
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleAssembleOutput, TimeLifecycleAssemblyInput, TimeLifecycleChangesInput, TimeLifecyclePatchSet, TimeLifecyclePrepareOutput, TimeLifecycleSnapshotApplyResult, TimeLifecycleWriteOutput, TimeLifecycleWriteState

PREPARE_KEY = CallKey("prepare")
ASSEMBLE_KEY = CallKey("assemble")
APPLY_KEY = CallKey("apply")
PREPARE_TARGET = CallTarget[TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, Never](
    NodeId("engine.write.mock_time_lifecycle.prepare_changes"), ContractId("engine.write.mock_time_lifecycle.prepare_changes"),
    ContractVersion("1"), TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, (),
)
ASSEMBLE_TARGET = CallTarget[TimeLifecycleAssemblyInput, TimeLifecycleAssembleOutput, Never](
    NodeId("engine.patch.mock_time_lifecycle.assemble_patch_set"), ContractId("engine.patch.mock_time_lifecycle.assemble_patch_set"),
    ContractVersion("1"), TimeLifecycleAssemblyInput, TimeLifecycleAssembleOutput, (),
)
APPLY_TARGET = CallTarget[TimeLifecyclePatchSet, TimeLifecycleSnapshotApplyResult, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError](
    NodeId("engine.snapshot.mock_time_lifecycle.apply_snapshot"), ContractId("engine.snapshot.mock_time_lifecycle.apply_snapshot"),
    ContractVersion("1"), TimeLifecyclePatchSet, TimeLifecycleSnapshotApplyResult,
    (SnapshotPublicNodeError, SnapshotOperationCancelledNodeError),
)


@dataclass(frozen=True, kw_only=True)
class WriteTimeLifecycleChangesNode(ResumablePythonNode[
    TimeLifecycleChangesInput, TimeLifecycleWriteOutput,
    SnapshotPublicNodeError | SnapshotOperationCancelledNodeError, TimeLifecycleWriteState,
]):
    id: NodeId = NodeId("engine.write.mock_time_lifecycle.write_changes")
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> TimeLifecycleChangesInput:
        raise RuntimeError("mixed write requires explicit invocation input")

    async def start(self, input: TimeLifecycleChangesInput) -> NodeStep[TimeLifecycleWriteOutput, TimeLifecycleWriteState]:
        return Call(PREPARE_KEY, PREPARE_TARGET, input, TimeLifecycleWriteState(request=input, stage="prepare"))

    async def resume(self, state: TimeLifecycleWriteState, event: ResumeEvent) -> NodeStep[TimeLifecycleWriteOutput, TimeLifecycleWriteState]:
        if not isinstance(event, CallResults):
            raise TypeError("mixed write requires a CALL result")
        if state.stage == "prepare":
            result = event.get(PREPARE_KEY, PREPARE_TARGET)
            if isinstance(result, CallSuccess):
                value = result.output.value
                if not isinstance(value, TimeLifecycleAssemblyInput):
                    return Complete(TimeLifecycleWriteOutput(value=value))
                return Call(ASSEMBLE_KEY, ASSEMBLE_TARGET, value,
                            TimeLifecycleWriteState(request=state.request, stage="assemble"))
        elif state.stage == "assemble":
            result = event.get(ASSEMBLE_KEY, ASSEMBLE_TARGET)
            if isinstance(result, CallSuccess):
                value = result.output.value
                if isinstance(value, PatchSetAssemblyRefused):
                    return Complete(TimeLifecycleWriteOutput(value=value))
                if type(value) is not TimeLifecyclePatchSet:
                    raise TypeError("unexpected mixed assembly result")
                return Call(APPLY_KEY, APPLY_TARGET, value,
                            TimeLifecycleWriteState(request=state.request, stage="apply"))
        elif state.stage == "apply":
            result = event.get(APPLY_KEY, APPLY_TARGET)
            if isinstance(result, CallSuccess):
                if type(result.output) is not TimeLifecycleSnapshotApplyResult:
                    raise TypeError("unexpected mixed apply result")
                return Complete(TimeLifecycleWriteOutput(value=result.output))
        else:
            raise TypeError("unknown mixed write stage")
        if isinstance(result, CallFailure):
            raise PythonNodeError(result.error)
        if isinstance(result, CallCancelled):
            raise asyncio.CancelledError
        if type(result) is CallRuntimeFailure:
            raise RuntimeError("mixed write child CALL failed")
        raise TypeError("unexpected mixed write CALL result")
