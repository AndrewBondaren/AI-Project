"""Two engine CALLs; time-domain.md, Time caller/DAG binding."""
import asyncio
from dataclasses import dataclass
from typing import Never

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.contracts.invocation.callTarget import CallTarget
from app.application.engine.contracts.invocation.nodeStep import Call, Complete, NodeStep
from app.application.engine.contracts.invocation.resumeEvent import CallCancelled, CallResults, CallRuntimeFailure, CallSuccess, ResumeEvent
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.dataModel.engine.dag.identity import CallKey, ContractId, ContractVersion, NodeId
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeAdvanceOutput, PrepareTimeChangesOutput, TimeAdvanceCallerPhase as Phase, TimeAdvanceCallerState
from app.dataModel.engine.nodes.time.contracts import PrepareTimeSectionInput, PrepareTimeSectionOutput
from app.dataModel.time.changes.advance import PrepareAdvance, TimeAdvanceProposal
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection

ADVANCE_KEY = CallKey("advance")
SECTION_KEY = CallKey("section")
ADVANCE_TARGET = CallTarget[PrepareAdvance, PrepareTimeAdvanceOutput, Never](
    NodeId("prepare_time_advance"), ContractId("engine.time.prepare_time_advance"), ContractVersion("1"),
    PrepareAdvance, PrepareTimeAdvanceOutput, ())
SECTION_TARGET = CallTarget[PrepareTimeSectionInput, PrepareTimeSectionOutput, Never](
    NodeId("prepare_time_section"), ContractId("engine.time.prepare_time_section"), ContractVersion("1"),
    PrepareTimeSectionInput, PrepareTimeSectionOutput, ())


@dataclass(frozen=True, kw_only=True)
class PrepareTimeChangesNode(ResumablePythonNode[PrepareAdvance, PrepareTimeChangesOutput, Never, TimeAdvanceCallerState]):
    id: NodeId = NodeId("prepare_time_changes")
    skip_on_replan: bool = False

    async def prepare_input(self, view: DAGReadView) -> PrepareAdvance:
        raise RuntimeError("prepare_time_changes requires explicit invocation input")

    async def start(self, input: PrepareAdvance) -> NodeStep[PrepareTimeChangesOutput, TimeAdvanceCallerState]:
        return Call(ADVANCE_KEY, ADVANCE_TARGET, input, TimeAdvanceCallerState(request=input, phase=Phase.ADVANCE))

    async def resume(self, state: TimeAdvanceCallerState, event: ResumeEvent) -> NodeStep[PrepareTimeChangesOutput, TimeAdvanceCallerState]:
        if not isinstance(event, CallResults):
            raise TypeError("Time advance caller requires a CALL result")
        if state.phase is Phase.ADVANCE:
            result = event.get(ADVANCE_KEY, ADVANCE_TARGET)
            if isinstance(result, CallSuccess):
                value = result.output.value
                if not isinstance(value, TimeAdvanceProposal):
                    return Complete(PrepareTimeChangesOutput(value=value))
                request = PrepareTimeAdvanceSection(proposal=value, operation_id=state.request.operation_id,
                    expected_world=state.request.base.publication)
                return Call(SECTION_KEY, SECTION_TARGET, PrepareTimeSectionInput(request=request),
                    TimeAdvanceCallerState(request=state.request, phase=Phase.SECTION))
        else:
            result = event.get(SECTION_KEY, SECTION_TARGET)
            if isinstance(result, CallSuccess):
                return Complete(PrepareTimeChangesOutput(value=result.output.value))
        if isinstance(result, CallCancelled):
            raise asyncio.CancelledError
        if isinstance(result, CallRuntimeFailure):
            raise RuntimeError("Time preparation child CALL failed")
        raise TypeError("unsupported Time preparation CALL result")
