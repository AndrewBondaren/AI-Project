"""Shared Snapshot DAG carriers; payload semantics remain with Snapshot."""
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.worldSnapshot.errors.publicFault import SnapshotPublicFault


class SnapshotPublicNodeError(NodeError):
    fault: SnapshotPublicFault


class SnapshotOperationCancelledNodeError(NodeError):
    outcome: OperationCancelled
