# TODO(B2/B2-L12): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.engine.runtime.dag.executionState, app.application.engine.runtime.dag.context.dagContext.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from __future__ import annotations
from app.application.engine.dag.executionLevelSnapshot import ExecutionLevelSnapshot
from app.application.engine.dag.executionTrace import ExecutionTrace


# LEGACY [чат, вне DAGEngine] LLMExecutionEngine.run → GraphCompiler.compile → DAGExecutor.execute.
class ExecutionState:

    # LEGACY [чат] LLMExecutionEngine.run создаёт состояние и для нового сообщения, и
    # при восстановлении SessionSnapshot.
    def __init__(self, message: str, session):

        #request context (read-only после init)
        self.message = message
        self.session = session
        self.task_type = None

        #execution data (пишут NodeRunner + LLMAggregateExecutor)
        self.node_status: dict[str, str] = {}
        self.node_results: dict[str, object] = {}
        self.node_errors: dict[str, list] = {}
        self.shared_context: dict = {}
        self.execution_order: list[str] = []

        #control flow (пишут ноды, читает DAGExecutor)
        self.pending_patches: list[dict] = []
        self.requires_replan: bool = False
        self.replan_reason: str | None = None
        self.next_task_type = None   # TaskType | None — Python-нода декларирует переход
        self.pass_number: int = 0    # инкрементируется LLMExecutionEngine per pass
        self.user_error: str | None = None  # user_message из PythonNodeError — fallback ответа

        #observability (append-only)
        self.traces: list[ExecutionTrace] = []
        self.snapshots: list[ExecutionLevelSnapshot] = []

        #infrastructure 
        self.cancel_token = None  # CancellationToken | None

        #final output
        self.final_result = None
