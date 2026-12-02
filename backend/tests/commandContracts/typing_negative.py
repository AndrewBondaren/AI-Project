"""Must fail type checking: a union admission result is not an integer."""

from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.dataModel.commandContracts.check import CommandUnionDeclaration, PythonUnionValue
from tests.commandContracts.test_command_union_admission import Commands

result: int = CommandContractVerifier().runtimeUnionVerify(CommandUnionDeclaration(Commands), PythonUnionValue({}))
