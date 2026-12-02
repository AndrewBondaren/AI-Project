"""In-process declaration metadata and static inspection results."""

from dataclasses import dataclass
from typing import Protocol, TypeAliasType
from typing_extensions import TypeForm
from pydantic import BaseModel, ConfigDict

from app.dataModel.commandContracts.issues import CommandContractIssue


@dataclass(frozen=True)
class CommandUnionDeclaration[T]:
    annotation: TypeForm[T]

    def __post_init__(self) -> None:
        if not isinstance(self.annotation, TypeAliasType):
            raise TypeError("declaration requires a named PEP 695 alias")
        if self.annotation.__type_params__ or not self.annotation.__module__:
            raise ValueError("declaration requires a closed, module-owned alias")

    @property
    def name(self) -> str:
        alias = self.annotation
        if not isinstance(alias, TypeAliasType):
            raise TypeError("declaration requires a named alias")
        module = alias.__module__
        if not module:
            raise ValueError("alias must have a module")
        return module + "." + alias.__name__


class CommandUnionMetadata(Protocol):
    @property
    def annotation(self) -> TypeForm[object]: ...

    @property
    def name(self) -> str: ...


@dataclass(frozen=True)
class CommandContractCheck:
    declarations: tuple[CommandUnionMetadata, ...]

    def __post_init__(self) -> None:
        if type(self.declarations) is not tuple:
            raise TypeError("declarations must be a tuple")
        if not self.declarations:
            raise ValueError("declarations must not be empty")
        for declaration in self.declarations:
            if type(declaration) is not CommandUnionDeclaration:
                raise TypeError("expected exact CommandUnionDeclaration")
        names = tuple(declaration.name for declaration in self.declarations)
        if len(set(names)) != len(names):
            raise ValueError("duplicate declaration names")


class CommandContractCheckResult(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    issues: tuple[CommandContractIssue, ...]

    @property
    def ok(self) -> bool:
        return not self.issues


@dataclass(frozen=True)
class PythonUnionValue:
    value: object
