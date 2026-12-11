"""Explicit registration for the Time section leaf."""

from typing import Never
from app.application.engine.contracts.invocation.continuationContract import ContinuationContract
from app.application.engine.nodes.time.prepareTimeAdvanceNode import PrepareTimeAdvanceNode
from app.application.engine.nodes.time.prepareTimeChangesNode import PrepareTimeChangesNode, ADVANCE_TARGET, SECTION_TARGET
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeAdvanceOutput, PrepareTimeChangesOutput, TimeAdvanceCallerState
from app.dataModel.time.changes.advance import PrepareAdvance

from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.nodes.time.prepareTimeSectionNode import PrepareTimeSectionNode
from app.application.engine.nodes.time.timeSettings.registration import _register_time_settings_nodes
from app.application.worldData.timeSettings.contractAdmission import admit_time_contracts
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from app.dataModel.engine.dag.identity import ContractId, ContractVersion
from app.dataModel.engine.nodes.time.contracts import PrepareTimeSectionInput, PrepareTimeSectionOutput


PREPARE_TIME_SECTION_CONTRACT = NodeContract[PrepareTimeSectionInput, PrepareTimeSectionOutput, Never](
    input_type=PrepareTimeSectionInput,
    output_type=PrepareTimeSectionOutput,
    contract_id=ContractId("engine.time.prepare_time_section"),
    version=ContractVersion("1"),
    reads=(),
    calls=(),
    error_types=(),
)


PREPARE_TIME_ADVANCE_CONTRACT = NodeContract[PrepareAdvance, PrepareTimeAdvanceOutput, Never](
    input_type=PrepareAdvance, output_type=PrepareTimeAdvanceOutput,
    contract_id=ADVANCE_TARGET.contract_id, version=ADVANCE_TARGET.version, reads=(), calls=(), error_types=())

PREPARE_TIME_CHANGES_CONTRACT = NodeContract[PrepareAdvance, PrepareTimeChangesOutput, Never](
    input_type=PrepareAdvance, output_type=PrepareTimeChangesOutput,
    contract_id=ContractId("engine.time.prepare_time_changes"), version=ContractVersion("1"),
    reads=(), calls=(ADVANCE_TARGET, SECTION_TARGET), error_types=(),
    continuation=ContinuationContract(ContractId("engine.time.prepare_time_changes.state"),
        ContractVersion("1"), TimeAdvanceCallerState))


def register_time_nodes(registry: NodeRegistry) -> None:
    admit_time_contracts()
    registry.register_python(PrepareTimeSectionNode, PythonNodeExecutor, PREPARE_TIME_SECTION_CONTRACT)
    registry.register_python(PrepareTimeAdvanceNode, PythonNodeExecutor, PREPARE_TIME_ADVANCE_CONTRACT)
    registry.register_resumable(PrepareTimeChangesNode, PythonNodeExecutor, PREPARE_TIME_CHANGES_CONTRACT)
    _register_time_settings_nodes(registry)
