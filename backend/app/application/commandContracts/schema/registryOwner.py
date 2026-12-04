"""Nominal owner closure checks; registry fields are never traversed."""
import typing
from typing import TypeVar, get_args
from pydantic import BaseModel
from .aliasResolution import expand_alias
from .types import AliasBinding

def _closed(annotation: object, bindings: tuple[AliasBinding, ...], aliases: tuple[object, ...]) -> bool:
    expanded = expand_alias(annotation, bindings, aliases)
    if expanded is not None:
        return _closed(expanded.annotation, expanded.bindings, expanded.aliases)
    if annotation is typing.Any or annotation is object or isinstance(annotation, (TypeVar, str, typing.ForwardRef)):
        return False
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        generic = annotation.__pydantic_generic_metadata__
        return annotation is not BaseModel and not generic["parameters"] and all(_closed(arg, bindings, aliases) for arg in generic["args"])
    return all(_closed(arg, bindings, aliases) for arg in get_args(annotation))

def require_registry_owner(annotation: object, bindings: tuple[AliasBinding, ...] = (), aliases: tuple[object, ...] = ()) -> type[BaseModel]:
    expanded = expand_alias(annotation, bindings, aliases)
    if expanded is not None:
        return require_registry_owner(expanded.annotation, expanded.bindings, expanded.aliases)
    if not isinstance(annotation, type) or not issubclass(annotation, BaseModel) or annotation is BaseModel:
        raise ValueError("concrete registry POJO required")
    if not _closed(annotation, bindings, aliases):
        raise ValueError("closed registry POJO required")
    return annotation
