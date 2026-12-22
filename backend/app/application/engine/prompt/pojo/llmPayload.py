# TODO(B2/B2-L24): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.engine.runtime.prompt.pojo.llmPayload.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from dataclasses import asdict, dataclass

from app.application.engine.prompt.pojo.nodeSection import NodeSection


# LEGACY [чат, вне DAGEngine] LLMGroupPayloadBuilder.build → LLMAggregateExecutor.execute и RepairBuilder.build.
@dataclass
class LLMPayload:
    player_message: str
    language: str
    global_dsl: str
    response_format_schema: dict
    sections: dict[str, NodeSection]  # node_id -> NodeSection

    # LEGACY [чат] LLMAggregateExecutor.execute без системной роли и LLMRepairPayload.to_dict вне ECONOMY.
    def to_dict(self) -> dict:
        payload = {
            "player_message": self.player_message,
            "language": self.language,
            "dsl": self.global_dsl,
            "response_format": self.response_format_schema,
        }
        for node_id, section in self.sections.items():
            payload[node_id] = asdict(section)
        return payload

    # LEGACY [чат] LLMAggregateExecutor.execute отделяет global_dsl для провайдеров с системной ролью.
    def to_user_dict(self) -> dict:
        """Payload without global_dsl — used when dsl is sent as system message."""
        payload = {
            "player_message": self.player_message,
            "language": self.language,
            "response_format": self.response_format_schema,
        }
        for node_id, section in self.sections.items():
            payload[node_id] = asdict(section)
        return payload
