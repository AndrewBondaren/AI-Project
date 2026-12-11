"""Time write parent: preparation, assembly and apply through Engine CALL."""
import asyncio
from dataclasses import dataclass
from typing import Never
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.nodeStep import Call, Complete, NodeStep
from app.application.engine.contracts.invocation.resumeEvent import CallCancelled, CallFailure, CallResults, CallRuntimeFailure, CallSuccess, ResumeEvent
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.composition.snapshotTime.contracts import TimePatchSet, TimePatchSetAssemblyInput, TimeSnapshotApplyResult
from app.composition.snapshotTime.nodeContracts import TimeAssemblePatchSetOutput, TimeWriteChangesInput, TimeWriteChangesOutput, TimeWriteChangesState
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractVersion, NodeId
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError, SnapshotOperationCancelledNodeError
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeChangesOutput
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from app.dataModel.time.changes.advance import PrepareAdvance
from app.dataModel.time.changes.section import TimeAdvanceSection

PREPARE_KEY = CallKey("prepare_changes")
ASSEMBLE_KEY = CallKey("assemble_patch_set")
APPLY_KEY = CallKey("apply_snapshot")
PREPARE_TARGET = CallTarget[PrepareAdvance, PrepareTimeChangesOutput, Never](
    NodeId("prepare_time_changes"), ContractId("engine.time.prepare_time_changes"), ContractVersion("1"),
    PrepareAdvance, PrepareTimeChangesOutput, ())
ASSEMBLE_TARGET = CallTarget[TimePatchSetAssemblyInput, TimeAssemblePatchSetOutput, Never](
    NodeId("engine.patch.time.assemble_patch_set"), ContractId("engine.patch.time.assemble_patch_set"), ContractVersion("1"),
    TimePatchSetAssemblyInput, TimeAssemblePatchSetOutput, ())
APPLY_TARGET = CallTarget[TimePatchSet, TimeSnapshotApplyResult, SnapshotPublicNodeError | SnapshotOperationCancelledNodeError](
    NodeId("engine.snapshot.time.apply_snapshot"), ContractId("engine.snapshot.time.apply_snapshot"), ContractVersion("1"),
    TimePatchSet, TimeSnapshotApplyResult, (SnapshotPublicNodeError, SnapshotOperationCancelledNodeError))


@dataclass(frozen=True, kw_only=True)
class WriteTimeChangesNode(ResumablePythonNode[TimeWriteChangesInput, TimeWriteChangesOutput,
                                            SnapshotPublicNodeError | SnapshotOperationCancelledNodeError, TimeWriteChangesState]):
    id: NodeId = NodeId("engine.write.time.write_changes")
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> TimeWriteChangesInput:
        raise RuntimeError("Time write requires explicit invocation input")

    async def start(self, input: TimeWriteChangesInput) -> NodeStep[TimeWriteChangesOutput, TimeWriteChangesState]:
        return Call(PREPARE_KEY, PREPARE_TARGET, input.request, TimeWriteChangesState(stage="prepare", request=input))

    async def resume(self, state: TimeWriteChangesState, event: ResumeEvent) -> NodeStep[TimeWriteChangesOutput, TimeWriteChangesState]:
        if not isinstance(event, CallResults):
            raise TypeError("Time write requires a CALL result")
        if state.stage == "prepare":
            result = event.get(PREPARE_KEY, PREPARE_TARGET)
            if isinstance(result, CallSuccess):
                value = result.output.value
                if not isinstance(value, TimeAdvanceSection):
                    return Complete(TimeWriteChangesOutput(value=value))
                original = state.request.assembly_input
                request = TimePatchSetAssemblyInput(
                    format_version=original.format_version, operation_id=original.operation_id,
                    preparation_fingerprint=original.preparation_fingerprint, world_uid=original.world_uid,
                    timeline_id=original.timeline_id, turn_id=original.turn_id, expected_world=original.expected_world,
                    expected_players=original.expected_players, sections=(value,))
                return Call(ASSEMBLE_KEY, ASSEMBLE_TARGET, request,
                            TimeWriteChangesState(stage="assemble", request=state.request))
        elif state.stage == "assemble":
            result = event.get(ASSEMBLE_KEY, ASSEMBLE_TARGET)
            if isinstance(result, CallSuccess):
                value = result.output.value
                if isinstance(value, PatchSetAssemblyRefused):
                    return Complete(TimeWriteChangesOutput(value=value))
                if type(value) is not TimePatchSet:
                    raise TypeError("unexpected Time assembly result")
                return Call(APPLY_KEY, APPLY_TARGET, value, TimeWriteChangesState(stage="apply", request=state.request))
        else:
            result = event.get(APPLY_KEY, APPLY_TARGET)
            if isinstance(result, CallSuccess):
                if type(result.output) is not TimeSnapshotApplyResult:
                    raise TypeError("unexpected Time apply result")
                return Complete(TimeWriteChangesOutput(value=result.output))
        if isinstance(result, CallFailure):
            raise PythonNodeError(result.error)
        if isinstance(result, CallCancelled):
            raise asyncio.CancelledError
        if isinstance(result, CallRuntimeFailure):
            raise RuntimeError("Time write child CALL failed")
        raise TypeError("unexpected Time write CALL result")
