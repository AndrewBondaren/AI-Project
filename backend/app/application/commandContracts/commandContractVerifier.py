"""Public command verification facade; schema algorithms belong to internal jobs."""
from app.dataModel.commandContracts.annotationSupport import CommandAnnotationSupport
from app.dataModel.commandContracts.check import CommandContractCheck, CommandContractCheckResult, CommandUnionDeclaration, PythonUnionValue
from .support.annotationSupportCompiler import AnnotationSupportCompiler
from .inspection.commandUnionInspector import CommandUnionInspector
from .runtime.pythonUnionAdmission import PythonUnionAdmission

class CommandContractVerifier:
    def __init__(self, *, annotation_support: CommandAnnotationSupport = CommandAnnotationSupport()) -> None:
        support = AnnotationSupportCompiler().prepare(annotation_support)
        self._static = CommandUnionInspector(support)
        self._runtime = PythonUnionAdmission()

    def staticUnionVerify(self, request: CommandContractCheck) -> CommandContractCheckResult:
        return self._static.inspect(request)

    def runtimeUnionVerify[T](self, declaration: CommandUnionDeclaration[T], value: PythonUnionValue) -> T:
        return self._runtime.validate(declaration, value)
