# TODO(B2/B2-L27): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.engine.runtime.repair.repairBuilder.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from app.application.engine.prompt.llmGroupPayloadBuilder import LLMGroupPayloadBuilder
from app.application.engine.prompt.pojo.llmRepairPayload import LLMRepairPayload
from app.application.engine.repair.dslFailureProjector import DSLFailureProjector


# LEGACY [чат, вне DAGEngine] EngineWiring.repair_orchestrator → сборка повторного запроса.
class RepairBuilder:

    # LEGACY [чат] EngineWiring.repair_orchestrator передаёт построитель группы и DSLFailureProjector.
    def __init__(self, payload_builder: LLMGroupPayloadBuilder, failure_projector: DSLFailureProjector):
        self.payload_builder = payload_builder
        self.failure_projector = failure_projector

    # LEGACY [чат] RepairOrchestrator.repair → LLMGroupPayloadBuilder.build и DSLFailureProjector.project.
    def build(
        self,
        failed_nodes: list,
        dsl_keys: dict,
        state,
    ) -> LLMRepairPayload:

        base = self.payload_builder.build(
            nodes=failed_nodes,
            dsl_keys=dsl_keys,
            state=state,
        )

        errors = self.failure_projector.project(failed_nodes, state)

        return LLMRepairPayload(
            player_message=base.player_message,
            language=base.language,
            global_dsl=base.global_dsl,
            response_format_schema=base.response_format_schema,
            sections=base.sections,
            errors=errors,
            mode=state.session.repair_mode,
        )
