"""Structural evidence from admitted objects, independent of their JSON serializers."""

from dataclasses import dataclass
from enum import Enum
from math import isfinite
from types import MemberDescriptorType, UnionType
from typing import Annotated, Literal, NewType, TypeGuard, Union, get_args, get_origin
from uuid import UUID

from pydantic import BaseModel

from app.application.engine.runtime.validation.contractValidator import ContractValidator
from app.dataModel.annotationPolicy import unwrap_wire_type
from app.dataModel.engine.dag.invocations.projection import Projection, ProjectionFormat, ProjectionKind as Kind
from app.dataModel.fields.validatedFieldPath import ModelIdentity
from app.ids import state_fingerprint


type Variant = type[BaseModel] | type[Enum]
type Variants = tuple[Variant, ...]


@dataclass(frozen=True)
class ProjectedValue:
    data: Projection
    variants: Variants


def fingerprint(format: ProjectionFormat, address: tuple[object, ...], projection: tuple[object, ...]) -> str:
    return state_fingerprint((format.version, address, projection))


def _tuple(value: object) -> TypeGuard[tuple[object, ...]]:
    return type(value) is tuple


def _declared(value: object, annotation: object) -> bool:
    """Follow the registered owner schema, including concrete branches inside tuples."""
    declared: object = unwrap_wire_type(annotation)
    if declared is None:
        return value is None
    origin = get_origin(declared)
    args: tuple[object, ...] = get_args(declared)
    if origin is Annotated:
        return _declared(value, args[0])
    if isinstance(declared, NewType):
        return _declared(value, declared.__supertype__)
    if origin is UnionType or origin is Union:
        return any(_declared(value, branch) for branch in args)
    if origin is Literal:
        return any(type(value) is type(item) and value == item for item in args)
    if origin is tuple and _tuple(value):
        if len(args) == 2 and args[1] is Ellipsis:
            return all(_declared(item, args[0]) for item in value)
        return len(args) == len(value) and all(_declared(item, arg) for item, arg in zip(value, args))
    return isinstance(declared, type) and type(value) is declared


def project_text(value: str) -> Projection:
    if type(value) is not str:
        raise ValueError("invalid projected string")
    return (Kind.STR, value)


def _project(value: object, variants: dict[tuple[str, str], Variant]) -> Projection:
    if value is None:
        return (Kind.NONE,)
    if isinstance(value, (BaseModel, Enum)):
        model = type(value)
        if variants.setdefault((model.__module__, model.__qualname__), model) is not model:
            raise ValueError("ambiguous protected variant identity")
    if isinstance(value, Enum):
        return (Kind.ENUM, type(value).__module__, type(value).__qualname__, _project(value.value, variants))
    if type(value) is bool:
        return (Kind.BOOL, value)
    if type(value) is int:
        return (Kind.INT, value)
    if type(value) is str:
        return project_text(value)
    if type(value) is bytes:
        return (Kind.BYTES, value.hex())
    if type(value) is UUID:
        return (Kind.UUID, value.hex)
    if type(value) is float and isfinite(value):
        return (Kind.FLOAT, value.hex())
    if _tuple(value):
        return (Kind.TUPLE, len(value), tuple(_project(item, variants) for item in value))
    if isinstance(value, BaseModel):
        identity = ModelIdentity.of(type(value))
        if value.__pydantic_private__:
            raise ValueError("private state in protected value")
        # User slots can live on a parent or mixin, outside both Pydantic and vars(value).
        if any(isinstance(member, MemberDescriptorType)
               for owner in type(value).__mro__ if owner is not BaseModel
               for member in vars(owner).values()):
            raise ValueError("custom slots in protected value")
        fields: list[tuple[str, Projection]] = []
        for name, field in sorted(type(value).model_fields.items()):
            item: object = vars(value)[name]
            if not _declared(item, field.annotation):
                raise ValueError("undeclared protected field variant")
            fields.append((name, _project(item, variants)))
        return (Kind.MODEL, identity.module, identity.qualname, tuple(fields))
    raise ValueError("unsupported protected value")


def project(value: BaseModel, expected: type[BaseModel]) -> ProjectedValue:
    if type(value) is not expected:
        raise ValueError("undeclared protected model variant")
    admitted, validation = ContractValidator().validate(value, expected)
    if admitted is None or not validation.ok:
        raise ValueError("invalid protected value")
    variants: dict[tuple[str, str], Variant] = {}
    data = _project(admitted, variants)
    return ProjectedValue(data, tuple(variants.values()))
