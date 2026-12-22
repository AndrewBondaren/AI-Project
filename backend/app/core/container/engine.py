"""Rules and DSL services. Legacy factories below no longer execute chat requests."""

from app.application.engine.responseResolver import ResponseResolver
from app.application.engine.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.execution.llmAggregateExecutor import LLMAggregateExecutor
from app.application.engine.prompt.dslRegistry import DSLRegistry
from app.application.engine.prompt.dslResolver import DSLResolver
from app.application.engine.prompt.llmGroupPayloadBuilder import LLMGroupPayloadBuilder
from app.application.engine.validation.llmValidator import LLMValidator
from app.application.engine.validation.contractValidator import ContractValidator
from app.application.engine.validation.nodeValidator import NodeValidator
from app.application.engine.repair.repairOrchestrator import RepairOrchestrator
from app.application.engine.repair.repairBuilder import RepairBuilder
from app.application.engine.repair.repairPatchApplier import RepairPatchApplier
from app.application.engine.repair.dslFailureProjector import DSLFailureProjector
from app.application.engine.rules.ruleEngine import RuleEngine
from app.application.engine.rules.ruleCompiler import RuleCompiler
from app.application.engine.rules.ruleHandlerRegistry import RuleHandlerRegistry
from app.application.engine.rules.taskRuleHandler import TaskRuleHandler

# Импорт нод = их регистрация в NODE_REGISTRY
import app.application.engine.nodes  # noqa: F401


class EngineWiring:
    """Shared dependencies and remaining legacy factories."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._rule_handler_registry = None
        self._rule_compiler = None
        self._rule_engine = None
        self._python_node_executor = None
        self._llm_aggregate_executor = None
        self._dsl_registry = None
        self._dsl_resolver = None
        self._payload_builder = None
        self._node_validator = None
        self._llm_validator = None
        self._repair_orchestrator = None
        self._repair_patch_applier = None
        self._response_resolver = None

    # =====================================================
    # RULES
    # =====================================================

    def rule_handler_registry(self):
        if self._rule_handler_registry is None:
            registry = RuleHandlerRegistry()
            registry.register("task", TaskRuleHandler())
            self._rule_handler_registry = registry
        return self._rule_handler_registry

    def rule_compiler(self):
        if self._rule_compiler is None:
            self._rule_compiler = RuleCompiler(
                registry=self.rule_handler_registry()
            )
        return self._rule_compiler

    def rule_engine(self):
        if self._rule_engine is None:
            self._rule_engine = RuleEngine()
        return self._rule_engine

    # =====================================================
    # PROMPT
    # =====================================================

    def dsl_registry(self):
        if self._dsl_registry is None:
            self._dsl_registry = DSLRegistry(base_path="app/dsl")
        return self._dsl_registry

    def dsl_resolver(self):
        if self._dsl_resolver is None:
            self._dsl_resolver = DSLResolver(
                dsl_registry=self.dsl_registry()
            )
        return self._dsl_resolver

    # LEGACY [вне чата] llm_aggregate_executor и repair_orchestrator → LLMGroupPayloadBuilder.
    def payload_builder(self):
        if self._payload_builder is None:
            self._payload_builder = LLMGroupPayloadBuilder(
                dsl_resolver=self.dsl_resolver()
            )
        return self._payload_builder

    # =====================================================
    # VALIDATION
    # =====================================================

    # LEGACY [вне чата] llm_validator → NodeValidator с доступом к старому state.
    def node_validator(self):
        if self._node_validator is None:
            self._node_validator = NodeValidator()
        return self._node_validator

    # LEGACY [вне чата] llm_aggregate_executor и repair_orchestrator → LLMValidator.
    def llm_validator(self):
        if self._llm_validator is None:
            self._llm_validator = LLMValidator(
                contract_validator=ContractValidator(),
                node_validator=self.node_validator()
            )
        return self._llm_validator

    # =====================================================
    # REPAIR
    # =====================================================

    # LEGACY [вне чата] RepairPatchApplier для pending_patches.
    def repair_patch_applier(self):
        if self._repair_patch_applier is None:
            self._repair_patch_applier = RepairPatchApplier()
        return self._repair_patch_applier

    # LEGACY [вне чата] llm_aggregate_executor → RepairOrchestrator с RepairBuilder и DSLFailureProjector.
    def repair_orchestrator(self):
        if self._repair_orchestrator is None:
            self._repair_orchestrator = RepairOrchestrator(
                dsl_resolver=self.dsl_resolver(),
                repair_builder=RepairBuilder(
                    payload_builder=self.payload_builder(),
                    failure_projector=DSLFailureProjector()
                ),
                llm_validator=self.llm_validator()
            )
        return self._repair_orchestrator

    # =====================================================
    # EXECUTION
    # =====================================================

    # LEGACY [вне чата] executors → PythonNodeExecutor для старых декораторов.
    def python_node_executor(self):
        if self._python_node_executor is None:
            self._python_node_executor = PythonNodeExecutor()
        return self._python_node_executor

    # LEGACY [вне чата] LLMAggregateExecutor для LLMGroup.
    def llm_aggregate_executor(self):
        if self._llm_aggregate_executor is None:
            self._llm_aggregate_executor = LLMAggregateExecutor(
                payload_builder=self.payload_builder(),
                llm_validator=self.llm_validator(),
                dsl_resolver=self.dsl_resolver(),
                dsl_registry=self.dsl_registry(),
                repair_orchestrator=self.repair_orchestrator(),
                router=self.llm_router()
            )
        return self._llm_aggregate_executor

    # LEGACY [вне чата] Реестр исполнителей Python для прежних деклараций.
    def executors(self) -> dict:
        return {
            PythonNodeExecutor: self.python_node_executor(),
        }

    # =====================================================
    # ENGINE
    # =====================================================

    # LEGACY [вне чата] ResponseResolver с таблицей _OUTPUT_NODE.
    def response_resolver(self):
        if self._response_resolver is None:
            self._response_resolver = ResponseResolver()
        return self._response_resolver
