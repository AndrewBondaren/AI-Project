"""Rules and DSL services. Legacy factories below no longer execute chat requests."""

from app.application.engine.execution.pythonNodeExecutor import PythonNodeExecutor
from app.application.engine.prompt.dslRegistry import DSLRegistry
from app.application.engine.prompt.dslResolver import DSLResolver
from app.application.engine.repair.repairPatchApplier import RepairPatchApplier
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
        self._dsl_registry = None
        self._dsl_resolver = None
        self._repair_patch_applier = None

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

    # =====================================================
    # REPAIR
    # =====================================================

    # LEGACY [вне чата] RepairPatchApplier для pending_patches.
    def repair_patch_applier(self):
        if self._repair_patch_applier is None:
            self._repair_patch_applier = RepairPatchApplier()
        return self._repair_patch_applier

    # =====================================================
    # EXECUTION
    # =====================================================

    # LEGACY [вне чата] executors → PythonNodeExecutor для старых декораторов.
    def python_node_executor(self):
        if self._python_node_executor is None:
            self._python_node_executor = PythonNodeExecutor()
        return self._python_node_executor

    # LEGACY [вне чата] Реестр исполнителей Python для прежних деклараций.
    def executors(self) -> dict:
        return {
            PythonNodeExecutor: self.python_node_executor(),
        }
