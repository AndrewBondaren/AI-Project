"""Alias substitution shared by schema inspection and support matching."""
from typing import TypeAliasType, get_args, get_origin
from .types import AliasBinding, ExpandedAlias

def expand_alias(annotation: object, bindings: tuple[AliasBinding, ...] = (), aliases: tuple[object, ...] = ()) -> ExpandedAlias | None:
    for binding in bindings:
        if annotation is binding.parameter:
            return ExpandedAlias(binding.value, tuple(item for item in bindings if item.parameter is not binding.parameter), binding.aliases)
    origin = get_origin(annotation)
    alias = annotation if isinstance(annotation, TypeAliasType) else origin
    if not isinstance(alias, TypeAliasType):
        return None
    if alias in aliases:
        raise ValueError("recursive non-model alias")
    args = get_args(annotation)
    if len(args) != len(alias.__type_params__):
        raise ValueError("unbound alias parameters")
    supplied = tuple(next(((item.value, item.aliases) for item in bindings if argument is item.parameter), (argument, aliases)) for argument in args)
    local = tuple(AliasBinding(parameter, value, scope) for parameter, (value, scope) in zip(alias.__type_params__, supplied))
    outer = tuple(item for item in bindings if all(item.parameter is not parameter for parameter in alias.__type_params__))
    try:
        value = alias.__value__
    except NameError as error:
        raise ValueError("unresolved alias") from error
    return ExpandedAlias(value, local + outer, aliases + (alias,))
