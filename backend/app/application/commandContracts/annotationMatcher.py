"""Pure normalization for trusted declarations and inspected field annotations."""

from dataclasses import fields
from .schema.aliasResolution import expand_alias
from .schema.types import AliasBinding, AnnotationParts, MetadataSignature, RegistrySignature
from typing import Annotated, get_args, get_origin

from pydantic import AfterValidator, StringConstraints
from pydantic.types import Strict

from app.dataModel.annotationPolicy import WireFieldPolicy
from app.dataModel.registryKey import RegistryKey


def annotation_parts(annotation: object, bindings: tuple[AliasBinding, ...] = (), active: tuple[object, ...] = ()) -> AnnotationParts:
    expanded = expand_alias(annotation, bindings, active)
    if expanded is not None:
        return annotation_parts(expanded.annotation, expanded.bindings, expanded.aliases)
    origin = get_origin(annotation)
    if origin is Annotated:
        args = get_args(annotation)
        base, metadata = annotation_parts(args[0], bindings, active)
        return AnnotationParts(base, metadata + args[1:])
    if origin is RegistryKey:
        owner, metadata = annotation_parts(get_args(annotation)[0], bindings, active)
        if metadata:
            raise ValueError("annotated registry owner")
        return AnnotationParts(RegistryKey[owner], ())
    return AnnotationParts(annotation, ())


def registry_signature(base: object, metadata: tuple[object, ...]) -> RegistrySignature:
    if get_origin(base) is not RegistryKey:
        raise ValueError("exact RegistryKey base required")
    tokens: list[MetadataSignature] = []
    validators = 0
    for item in metadata:
        if type(item) is AfterValidator:
            validators += 1
            if not callable(item.func):
                raise TypeError("validator must be callable")
            tokens.append(MetadataSignature(AfterValidator, (id(item.func),)))
        elif type(item) is WireFieldPolicy:
            tokens.append(MetadataSignature(WireFieldPolicy, (item.value,)))
        elif isinstance(item, (Strict, StringConstraints)) and type(item) in (Strict, StringConstraints):
            tokens.append(MetadataSignature(type(item), tuple(getattr(item, field.name) for field in fields(item))))
        else:
            raise ValueError("unsupported owning metadata")
    if validators != 1:
        raise ValueError("exactly one AfterValidator required")
    return RegistrySignature(RegistryKey, id(get_args(base)[0]), tuple(tokens))
