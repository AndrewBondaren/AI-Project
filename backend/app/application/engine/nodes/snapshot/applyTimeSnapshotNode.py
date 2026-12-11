"""One public Snapshot apply call; only declared public carriers are mapped."""
from dataclasses import dataclass, field
from app.application.engine.contracts.dagReadView import DAGReadView
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.application.worldSnapshot.contracts.applyPort import IWorldSnapshotApply
from app.application.worldSnapshot.errors import SnapshotPublicError, SnapshotOperationCancelledError
from app.composition.snapshotTime.contracts import TimePatchSet, TimeSnapshotApplyResult
from app.dataModel.engine.dag.identity import NodeId
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError, SnapshotOperationCancelledNodeError
from app.dataModel.time.changes.section import TimeAdvanceSection


@dataclass(frozen=True, kw_only=True)
class ApplyTimeSnapshotNode(PythonNode[TimePatchSet, TimeSnapshotApplyResult,
                                    SnapshotPublicNodeError | SnapshotOperationCancelledNodeError]):
    id: NodeId = NodeId("engine.snapshot.time.apply_snapshot")
    skip_on_replan: bool = False
    snapshot: IWorldSnapshotApply[TimeAdvanceSection, TimeSnapshotApplyResult] = field(repr=False, compare=False)

    async def prepare_input(self, view: DAGReadView) -> TimePatchSet:
        raise RuntimeError("Time apply requires explicit invocation input")

    async def execute(self, input: TimePatchSet) -> TimeSnapshotApplyResult:
        try:
            return await self.snapshot.apply(input)
        except SnapshotPublicError as exc:
            raise PythonNodeError(SnapshotPublicNodeError(fault=exc.fault)) from exc
        except SnapshotOperationCancelledError as exc:
            raise PythonNodeError(SnapshotOperationCancelledNodeError(outcome=exc.outcome)) from exc
