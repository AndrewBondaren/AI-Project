"""One public apply call, preserving the existing Snapshot error carriers."""
from dataclasses import dataclass, field

from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.application.worldSnapshot.contracts.applyPort import IWorldSnapshotApply
from app.application.worldSnapshot.errors import SnapshotOperationCancelledError, SnapshotPublicError
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.engine.nodes.snapshot.errors import SnapshotOperationCancelledNodeError, SnapshotPublicNodeError
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecyclePatchSet, TimeLifecycleSection, TimeLifecycleSnapshotApplyResult


@dataclass(frozen=True, kw_only=True)
class ApplyTimeLifecycleSnapshotNode(PythonNode[
    TimeLifecyclePatchSet, TimeLifecycleSnapshotApplyResult,
    SnapshotPublicNodeError | SnapshotOperationCancelledNodeError,
]):
    id: NodeId = NodeId("engine.snapshot.mock_time_lifecycle.apply_snapshot")
    skip_on_replan: bool = False
    snapshot: IWorldSnapshotApply[TimeLifecycleSection, TimeLifecycleSnapshotApplyResult] = field(repr=False, compare=False)

    async def prepare_input(self, view: DAGReadView) -> TimeLifecyclePatchSet:
        raise RuntimeError("mixed apply requires explicit invocation input")

    async def execute(self, input: TimeLifecyclePatchSet) -> TimeLifecycleSnapshotApplyResult:
        try:
            return await self.snapshot.apply(input)
        except SnapshotPublicError as exc:
            raise PythonNodeError(SnapshotPublicNodeError(fault=exc.fault)) from exc
        except SnapshotOperationCancelledError as exc:
            raise PythonNodeError(SnapshotOperationCancelledNodeError(outcome=exc.outcome)) from exc
