from dataclasses import dataclass, field

from app.application.engine.nodes.pojo.pythonNode import PythonNode


# LEGACY [вне графа] Ссылка только в PrepareAnalysisContextNode.handler. Вызовов обработчика не найдено.
async def prepare_analysis_context(state, context=None):
    return {
        "message": state.message,
        "analysis_depth": "deep",
    }


# LEGACY [вне графа] nodes/__init__.py импортирует модуль, но prepare_context не зарегистрирован в NODE_REGISTRY.
@dataclass(frozen=True, kw_only=True)
class PrepareAnalysisContextNode(PythonNode):
    id: str = "prepare_context"
    name: str = "Prepare Analysis Context"
    supported_tasks: list = field(default_factory=list)  # или list[TaskType]
    rules: list = field(default_factory=list)            # или list[Rule]
    deps: list[str] = field(default_factory=list)
    handler = prepare_analysis_context  # без field() — callable как class attribute
