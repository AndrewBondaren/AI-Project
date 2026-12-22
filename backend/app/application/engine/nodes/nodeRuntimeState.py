from app.dataModel.engine.dag.nodeStatus import NodeStatus


# LEGACY [unused] No backend callers found for NodeRuntimeState. NodeStatus is shared with DAGEngine.
class NodeRuntimeState:

    # LEGACY [unused] Chat tracks status in ExecutionState.node_status without constructing this class.
    def __init__(self):
        self.status = NodeStatus.IDLE
        self.last_error = None
        self.attempts = 0
