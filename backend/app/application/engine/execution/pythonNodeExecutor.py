# TODO(B2/B2-L15): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.engine.runtime.execution.pythonNodeExecutor.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.application.engine.nodes.pojo.nodeResult import NodeResult


# LEGACY [чат, вне DAGEngine] EngineWiring.executors связывает executor_cls старых Python-нод с экземпляром.
class PythonNodeExecutor:

    # LEGACY [вне чата] Обёртка node.execute(state, context). Прежний вызывающий NodeRunner удалён.
    async def execute(self, node, state, context) -> "NodeResult":
        return await node.execute(state, context)
