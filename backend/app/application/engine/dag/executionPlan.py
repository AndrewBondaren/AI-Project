# TODO(B2/B2-L10): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.engine.runtime.dag.executionPlan.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from dataclasses import dataclass, field
from app.application.engine.nodes.pojo.compiledNode import CompiledNode


# LEGACY [чат, вне DAGEngine] GraphCompiler._build_llm_groups → DAGExecutor.execute → LLMAggregateExecutor.execute.
@dataclass
class LLMGroup:
    """
    Одна temperature-группа LLM-нод.
    Все ноды группы выполняются как единый агрегированный LLM-вызов.
    """
    temperature: float
    levels: list[list[str]]          # топологические уровни внутри группы


# LEGACY [чат, вне DAGEngine] GraphCompiler.compile → LLMExecutionEngine.run → DAGExecutor.execute.
@dataclass
class ExecutionPlan:
    """
    Результат компиляции DAG.

    Порядок выполнения:
      1. pre_llm_levels   — Python-ноды до LLM (asyncio.gather по уровням)
      2. llm_groups       — LLM-группы, отсортированные по temperature ASC;
                            каждая группа — один агрегированный вызов
      3. post_llm_levels  — Python-ноды после LLM (asyncio.gather по уровням)

    nodes — плоский словарь node_id -> CompiledNode для быстрого доступа.
    """
    pre_llm_levels:  list[list[str]]     # уровни Kahn внутри pre_llm фазы
    llm_groups:      list[LLMGroup]      # группы по temperature, ASC
    post_llm_levels: list[list[str]]     # уровни Kahn внутри post_llm фазы

    nodes:           dict[str, CompiledNode]
    estimated_cost:  float = 0.0
