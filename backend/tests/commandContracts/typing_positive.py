from typing import assert_type

from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.dataModel.commandContracts.check import CommandContractCheck, CommandUnionDeclaration, PythonUnionValue
from tests.commandContracts.test_command_union_admission import Commands
from app.dataModel.commandContracts.annotationSupport import CommandAnnotationSupport, RegistryKeyAnnotationSupport
from tests.commandContracts.test_annotation_support import Key, Owner

support = CommandAnnotationSupport((RegistryKeyAnnotationSupport(Key[Owner]),))
supported_verifier = CommandContractVerifier(annotation_support=support)

declaration = CommandUnionDeclaration(Commands)
request = CommandContractCheck((declaration,))
result = CommandContractVerifier().runtimeUnionVerify(declaration, PythonUnionValue({}))
assert_type(result, Commands)
