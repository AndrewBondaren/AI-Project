"""Reachable payload schema inspection; no configuration or value admission."""
from enum import StrEnum
from collections.abc import Callable
import typing
from types import UnionType
from typing import Annotated, Literal, TypeVar, Union, get_args, get_origin

from pydantic import BaseModel, StringConstraints
from pydantic.types import Strict
from pydantic.fields import FieldInfo
from pydantic._internal._core_utils import get_type_ref
from pydantic._internal._forward_ref import PydanticRecursiveRef

from app.dataModel.registryKey import RegistryKey
from app.application.commandContracts.annotationMatcher import annotation_parts, registry_signature
from app.dataModel.annotationPolicy import WireFieldPolicy, EnumWire
from app.dataModel.commandContracts.issues import CommandContractIssueCode as Code
from app.dataModel.commandContracts.issues import (
    CommandSchemaSegment, CommandSchemaFieldSegment, CommandSchemaIndexSegment,
    CommandSchemaSegmentKind as SegmentKind,
)

from app.application.commandContracts.schema.types import AliasBinding, RegistrySignature
from ..schema.aliasResolution import expand_alias
from ..schema.registryOwner import require_registry_owner

class PayloadInspector:
    @staticmethod
    def inspect_metadata(metadata: object, path: tuple[CommandSchemaSegment, ...], issue: Callable[[Code, tuple[CommandSchemaSegment, ...], str], None], active: tuple[int, ...] = ()) -> None:
        if id(metadata) in active:
            issue(Code.UNSUPPORTED_SCHEMA, path, "recursive field metadata")
            return
        if callable(getattr(metadata, "__get_pydantic_core_schema__", None)):
            issue(Code.UNSUPPORTED_SCHEMA, path, "custom metadata schema")
        if isinstance(metadata, FieldInfo):
            for child in metadata.metadata:
                PayloadInspector.inspect_metadata(child, path, issue, active + (id(metadata),))

    @staticmethod
    def inspect(annotation: object, path: tuple[CommandSchemaSegment, ...], active: set[type[BaseModel]], issue: Callable[[Code, tuple[CommandSchemaSegment, ...], str], None], bindings: tuple[AliasBinding, ...] = (), aliases: tuple[object, ...] = (), *, supported: tuple[RegistrySignature, ...] = ()) -> None:
        try:
            base, metadata = annotation_parts(annotation, bindings)
        except ValueError:
            base, metadata = annotation, ()
        if get_origin(base) is RegistryKey and any(callable(getattr(item, "__get_pydantic_core_schema__", None)) for item in metadata):
            try:
                signature = registry_signature(base, metadata)
            except (TypeError, ValueError):
                signature = None
            if signature in supported:
                return
            # Never retry a smaller inner annotation after a full-form mismatch.
            issue(Code.UNSUPPORTED_SCHEMA, path, "unsupported complete registry annotation")
            return
        if isinstance(annotation, PydanticRecursiveRef):
            # Match Pydantic's reference identity, including generic arguments.
            # Only an active model closes a cycle; unknown references remain errors.
            if not any(get_type_ref(model) == annotation.type_ref for model in active):
                issue(Code.UNSUPPORTED_SCHEMA, path, "unresolved recursive model reference")
            return
        try:
            expanded = expand_alias(annotation, bindings, aliases)
        except ValueError as error:
            issue(Code.UNSUPPORTED_SCHEMA, path, str(error))
            return
        if expanded is not None:
            PayloadInspector.inspect(expanded.annotation, path, active, issue, expanded.bindings, expanded.aliases, supported=supported)
            return
        origin = get_origin(annotation)
        if origin is RegistryKey:
            try:
                require_registry_owner(get_args(annotation)[0], bindings, aliases)
            except ValueError as error:
                issue(Code.OPEN_TYPE, path + (CommandSchemaIndexSegment(kind=SegmentKind.TYPE_ARGUMENT, index=0),), str(error))
            return
        if annotation is RegistryKey:
            issue(Code.OPEN_TYPE, path, "registry owner required")
            return
        origin = get_origin(annotation)
        if origin is Annotated:
            for metadata in get_args(annotation)[1:]:
                PayloadInspector.inspect_metadata(metadata, path, issue)
                if not isinstance(metadata, (WireFieldPolicy, EnumWire, FieldInfo)) and type(metadata) not in (Strict, StringConstraints):
                    issue(Code.UNSUPPORTED_SCHEMA, path, "opaque annotation metadata")
            PayloadInspector.inspect(get_args(annotation)[0], path, active, issue, bindings, aliases, supported=supported)
            return
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            parameters = annotation.__pydantic_generic_metadata__["parameters"]
            if annotation is BaseModel or any(not any(parameter is bound for bound, _, _ in bindings) for parameter in parameters):
                issue(Code.OPEN_TYPE, path, "concrete model required")
                return
            for index, parameter in enumerate(parameters):
                PayloadInspector.inspect(parameter, path + (CommandSchemaIndexSegment(kind=SegmentKind.PARAMETER, index=index),), active, issue, bindings, aliases, supported=supported)
            if annotation in active:
                return
            if annotation.model_config.get("revalidate_instances") != "always":
                issue(Code.PAYLOAD_REVALIDATION_REQUIRED, path, "payload models must revalidate always")
            if any("__get_pydantic_core_schema__" in base.__dict__ for base in annotation.__mro__ if base is not BaseModel):
                issue(Code.UNSUPPORTED_SCHEMA, path, "custom schema requires explicit support")
            active.add(annotation)
            for name, field in annotation.model_fields.items():
                field_path = path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name=name),)
                field_annotation = Annotated[field.annotation, *field.metadata] if field.metadata else field.annotation
                try:
                    field_base, _ = annotation_parts(field_annotation, bindings)
                except ValueError:
                    field_base = None
                if get_origin(field_base) is RegistryKey:
                    PayloadInspector.inspect(field_annotation, field_path, active, issue, bindings, supported=supported)
                else:
                    for metadata in field.metadata:
                        PayloadInspector.inspect_metadata(metadata, field_path, issue)
                    PayloadInspector.inspect(field.annotation, field_path, active, issue, bindings, supported=supported)
            active.remove(annotation)
            return
        if origin in (tuple, list, dict, set, frozenset, Union, UnionType):
            if not get_args(annotation) and annotation not in (tuple[()], typing.Tuple[()]):
                issue(Code.OPEN_TYPE, path, "container parameters required")
            for index, argument in enumerate(get_args(annotation)):
                if argument is not Ellipsis:
                    segment_kind = SegmentKind.BRANCH if origin in (Union, UnionType) else SegmentKind.TYPE_ARGUMENT
                    PayloadInspector.inspect(argument, path + (CommandSchemaIndexSegment(kind=segment_kind, index=index),), active, issue, bindings, aliases, supported=supported)
            return
        if origin is Literal or annotation in (str, int, float, bool, bytes, type(None)):
            return
        if isinstance(annotation, type) and issubclass(annotation, StrEnum):
            if callable(getattr(annotation, "__get_pydantic_core_schema__", None)):
                issue(Code.UNSUPPORTED_SCHEMA, path, "custom enum schema")
            return
        if isinstance(annotation, TypeVar) or annotation is object or annotation is typing.Any:
            issue(Code.OPEN_TYPE, path, "open payload type")
        else:
            issue(Code.UNSUPPORTED_SCHEMA, path, "schema form not supported")
