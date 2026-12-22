# LEGACY [чат, вне DAGEngine] nodes/__init__.py → эти импорты запускают register_llm для группы INTENT_DETECTION.
from app.application.engine.nodes.pojo.llm.intentDetection.intentDetectionNode import IntentDetectionNode
from app.application.engine.nodes.pojo.llm.intentDetection.contextSnapGathererNode import ContextSnapGathererNode

__all__ = ["IntentDetectionNode", "ContextSnapGathererNode"]
