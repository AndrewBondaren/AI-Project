"""Owning Pydantic admission of one Python union value."""
from pydantic import TypeAdapter
from app.dataModel.commandContracts.check import CommandUnionDeclaration, PythonUnionValue

class PythonUnionAdmission:
    def validate[T](self, declaration: CommandUnionDeclaration[T], value: PythonUnionValue) -> T:
        if type(declaration) is not CommandUnionDeclaration or type(value) is not PythonUnionValue:
            raise TypeError("expected exact declaration and PythonUnionValue")
        return TypeAdapter[T](declaration.annotation).validate_python(value.value, strict=True)
