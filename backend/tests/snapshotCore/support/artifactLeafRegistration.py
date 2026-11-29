"""Finite registrations for local leaf tests, never a production route."""
from app.application.engine.nodes.artifacts.prepareArtifactNode import PrepareArtifactNode
from app.application.engine.nodes.artifacts.stage.stageArtifactNode import StageArtifactNode
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.dataModel.engine.dag.identity import NodeId, ContractId, ContractVersion
from app.dataModel.engine.dag.artifacts.prepareArtifact import PrepareArtifactInput, PrepareArtifactOutput, PrepareArtifactError
from app.dataModel.engine.dag.artifacts.stageArtifact import StageInput, StageArtifactOutput, StageArtifactError
from tests.snapshotCore.support.fakeSection import FakePrepared
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor


class TestPrepareArtifactNode(PrepareArtifactNode[FakePrepared]):
    id = NodeId("test.artifacts.prepare")


class TestStageArtifactNode(StageArtifactNode[FakePrepared]):
    id = NodeId("test.artifacts.stage")


PREPARE_CONTRACT = NodeContract(
    PrepareArtifactInput[FakePrepared], PrepareArtifactOutput[FakePrepared],
    ContractId("test.artifacts.prepare"), ContractVersion("1"), (), error_types=(PrepareArtifactError,),
)
STAGE_CONTRACT = NodeContract(
    StageInput[FakePrepared], StageArtifactOutput,
    ContractId("test.artifacts.stage"), ContractVersion("1"), (), error_types=(StageArtifactError,),
)


def register_artifact_leaves(registry: NodeRegistry) -> None:
    registry.register_python(TestPrepareArtifactNode, PythonNodeExecutor, PREPARE_CONTRACT)
    registry.register_python(TestStageArtifactNode, PythonNodeExecutor, STAGE_CONTRACT)
