"""Prepare the closed mixed input through Lifecycle then Time CALLs."""
import asyncio
from dataclasses import dataclass
from typing import Never

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.nodeStep import Call, Complete, NodeStep
from app.application.engine.contracts.invocation.resumeEvent import CallCancelled, CallResults, CallRuntimeFailure, CallSuccess, ResumeEvent
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractVersion, NodeId
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeChangesOutput
from app.dataModel.lifecycle.results.errors import LifecycleSectionRefused
from app.dataModel.time.changes.advance import PrepareAdvance
from app.dataModel.time.changes.section import TimeAdvanceSection
from tests.lifecycle.support.mixedContracts import LifecycleSectionAB
from tests.lifecycle.support.nodeContracts import SectionNodeInputAB, SectionNodeOutputAB
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleAssemblyInput, TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, TimeLifecyclePrepareState

LIFECYCLE_KEY = CallKey("lifecycle")
TIME_KEY = CallKey("time")
LIFECYCLE_TARGET = CallTarget[SectionNodeInputAB, SectionNodeOutputAB, Never](
    NodeId("engine.lifecycle.prepare_section"), ContractId("engine.lifecycle.prepare_section"),
    ContractVersion("1"), SectionNodeInputAB, SectionNodeOutputAB, (),
)
TIME_TARGET = CallTarget[PrepareAdvance, PrepareTimeChangesOutput, Never](
    NodeId("prepare_time_changes"), ContractId("engine.time.prepare_time_changes"),
    ContractVersion("1"), PrepareAdvance, PrepareTimeChangesOutput, (),
)


@dataclass(frozen=True, kw_only=True)
class PrepareTimeLifecycleChangesNode(ResumablePythonNode[
    TimeLifecycleChangesInput, TimeLifecyclePrepareOutput, Never, TimeLifecyclePrepareState,
]):
    id: NodeId = NodeId("engine.write.mock_time_lifecycle.prepare_changes")
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> TimeLifecycleChangesInput:
        raise RuntimeError("mixed preparation requires explicit invocation input")

    async def start(self, input: TimeLifecycleChangesInput) -> NodeStep[TimeLifecyclePrepareOutput, TimeLifecyclePrepareState]:
        return Call(LIFECYCLE_KEY, LIFECYCLE_TARGET, SectionNodeInputAB(request=input.section_request),
                    TimeLifecyclePrepareState(request=input, stage="lifecycle", lifecycle_section=None))

    async def resume(self, state: TimeLifecyclePrepareState, event: ResumeEvent) -> NodeStep[TimeLifecyclePrepareOutput, TimeLifecyclePrepareState]:
        if not isinstance(event, CallResults):
            raise TypeError("mixed preparation requires a CALL result")
        if state.stage == "lifecycle":
            result = event.get(LIFECYCLE_KEY, LIFECYCLE_TARGET)
            if isinstance(result, CallSuccess):
                value = result.output.value
                if isinstance(value, LifecycleSectionRefused):
                    return Complete(TimeLifecyclePrepareOutput(value=value))
                if type(value) is not LifecycleSectionAB:
                    raise TypeError("unexpected Lifecycle section result")
                return Call(TIME_KEY, TIME_TARGET, state.request.time_request,
                            TimeLifecyclePrepareState(request=state.request, stage="time", lifecycle_section=value))
        elif state.stage == "time":
            result = event.get(TIME_KEY, TIME_TARGET)
            if isinstance(result, CallSuccess):
                value = result.output.value
                if not isinstance(value, TimeAdvanceSection):
                    return Complete(TimeLifecyclePrepareOutput(value=value))
                lifecycle_section = state.lifecycle_section
                if lifecycle_section is None:
                    raise TypeError("time continuation requires the completed Lifecycle section")
                original = state.request.assembly_input
                request = TimeLifecycleAssemblyInput(
                    format_version=original.format_version, operation_id=original.operation_id,
                    preparation_fingerprint=original.preparation_fingerprint, world_uid=original.world_uid,
                    timeline_id=original.timeline_id, turn_id=original.turn_id,
                    expected_world=original.expected_world, expected_players=original.expected_players,
                    sections=(state.request.subject_section, lifecycle_section, value),
                )
                return Complete(TimeLifecyclePrepareOutput(value=request))
        else:
            raise TypeError("unknown mixed preparation stage")
        if isinstance(result, CallCancelled):
            raise asyncio.CancelledError
        if isinstance(result, CallRuntimeFailure):
            raise RuntimeError("mixed preparation child CALL failed")
        raise TypeError("unexpected mixed preparation CALL result")
