from dataclasses import dataclass
from typing import Callable, Awaitable, Any, Optional
from app.application.engine.nodes.pojo.baseNode import BaseNode
from app.application.engine.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.nodes.nodeRegistry import register_python


# LEGACY [вне графа] Локальная база PythonFilterNode. Старый реестр проверяет другой класс из pojo/pythonNode.py.
@dataclass(frozen=True)
class PythonNode(BaseNode):
    handler: Optional[Callable[..., Awaitable[Any]]] = None


# LEGACY [вне графа] Декоратор есть, но nodes/__init__.py не импортирует этот модуль.
# В реестре чата python_filter_node нет.
@register_python(executor_cls=PythonNodeExecutor)
@dataclass(frozen=True)
class PythonFilterNode(PythonNode):
    id: str = "python_filter_node"
    name: str = "Python Filter"
