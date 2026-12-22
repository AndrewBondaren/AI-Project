# TODO(B2/B2-L20): Удалить legacy-модуль целиком после GEN-DAG-1 handoff/B1 и проверки всех usages.
# Замена: app.application.engine.runtime.validation.llmValidator.
# Реестр классов/методов: .cursor/plans/dag-typing-1.md, раздел B2.1.

from app.application.engine.validation.validationStatus import ValidationResult, ValidationStatus
from app.application.engine.validation.nodeValidationContext import NodeValidationContext


# LEGACY [чат, вне DAGEngine] EngineWiring.llm_validator → LLMAggregateExecutor и RepairOrchestrator.
class LLMValidator:

    # LEGACY [чат] EngineWiring.llm_validator передаёт ContractValidator и NodeValidator.
    def __init__(self, contract_validator, node_validator):
        self.contract_validator = contract_validator
        self.node_validator = node_validator

    # LEGACY [чат] LLMAggregateExecutor._validate_all и RepairOrchestrator._validate_failed проверяют ответ ноды.
    def validate(self, ctx: NodeValidationContext) -> ValidationResult:

        # 1. структура contract_json
        if ctx.node.contract_json:
            result = self.contract_validator.validate(
                output=ctx.output,
                contract=ctx.node.contract_json,
            )
            if not result.ok:
                return result

        # 2. бизнес-логика
        if ctx.node.validator:
            return self.node_validator.validate(ctx)

        return ValidationResult(status=ValidationStatus.OK)
