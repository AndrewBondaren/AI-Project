# TODO(B2/B2-L04): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.engine.nodeTypes.pythonNode.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from dataclasses import dataclass, field
from typing import Literal

from .baseNode import BaseNode


# LEGACY [чат, вне DAGEngine] NodeRegistry._register проверяет тип, GraphCompiler._split_by_phase читает phase.
@dataclass(frozen=True, kw_only=True)
class PythonNode(BaseNode):
    phase: Literal["pre_llm", "post_llm"] = "pre_llm"
    skip_on_replan: bool = True  # False = всегда перезапускать на новом pass (gate-ноды с внешним состоянием)
    possible_errors: list[type] = field(default_factory=list)

    # LEGACY [заглушка] PythonNodeExecutor.execute вызывает переопределения нод. Вызовов этой заглушки не найдено.
    async def execute(self, state, context):
        raise NotImplementedError(f"PythonNode '{self.id}' must implement execute()")
