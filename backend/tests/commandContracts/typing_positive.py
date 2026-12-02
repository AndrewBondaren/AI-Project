from typing import assert_type

from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.dataModel.commandContracts.check import CommandContractCheck, CommandUnionDeclaration, PythonUnionValue
from tests.commandContracts.test_command_union_admission import Commands

declaration = CommandUnionDeclaration(Commands)
request = CommandContractCheck((declaration,))
result = CommandContractVerifier().runtimeUnionVerify(declaration, PythonUnionValue({}))
assert_type(result, Commands)
