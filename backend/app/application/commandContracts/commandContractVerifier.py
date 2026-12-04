"""Explicit command declaration inspection and independent Python admission."""

from enum import StrEnum
from collections.abc import Callable
import typing
from types import UnionType
from typing import Annotated, Literal, TypeAliasType, TypeVar, Union, get_args, get_origin

from pydantic import BaseModel, StringConstraints, TypeAdapter
from pydantic.types import Strict
from pydantic.fields import FieldInfo
from pydantic._internal._core_utils import get_type_ref
from pydantic._internal._forward_ref import PydanticRecursiveRef

from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.registryKey import RegistryKey
from app.dataModel.annotationPolicy import WireFieldPolicy, EnumWire
from app.dataModel.validation.modelContractChecks import ModelContractChecks
from app.dataModel.commandContracts.check import CommandContractCheck, CommandContractCheckResult, CommandUnionDeclaration, PythonUnionValue
from app.dataModel.commandContracts.issues import CommandContractIssue, CommandContractIssueCode as Code
from app.dataModel.commandContracts.issues import (
    CommandSchemaSegment, CommandSchemaFieldSegment, CommandSchemaIndexSegment,
    CommandSchemaSegmentKind as SegmentKind,
)
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class CommandContractVerifier:
    def runtimeUnionVerify[T](self, declaration: CommandUnionDeclaration[T], value: PythonUnionValue) -> T:
        if type(declaration) is not CommandUnionDeclaration or type(value) is not PythonUnionValue:
            raise TypeError("expected exact declaration and PythonUnionValue")
        return TypeAdapter[T](declaration.annotation).validate_python(value.value, strict=True)

    def staticUnionVerify(self, request: CommandContractCheck) -> CommandContractCheckResult:
        if type(request) is not CommandContractCheck:
            raise TypeError("expected exact CommandContractCheck")
        errors = ValidatorAggregationHelper((CommandContractIssue,))
        for declaration in request.declarations:
            def issue(code: Code, path: tuple[CommandSchemaSegment, ...], message: str) -> None:
                errors.add(CommandContractIssue(code=code, declaration_name=declaration.name, schema_path=path, message=message))

            annotation: object = declaration.annotation
            seen_aliases: set[TypeAliasType] = set()
            discriminator: object = None
            union_fields: list[FieldInfo] = []
            while True:
                if isinstance(annotation, TypeAliasType) and annotation not in seen_aliases:
                    seen_aliases.add(annotation)
                    try:
                        annotation = annotation.__value__
                    except NameError:
                        issue(Code.UNSUPPORTED_SCHEMA, (), "unresolved alias")
                        break
                elif get_origin(annotation) is Annotated:
                    args = get_args(annotation)
                    annotation = args[0]
                    layer_fields: list[FieldInfo] = []
                    for metadata in args[1:]:
                        self._inspect_metadata(metadata, (), issue)
                        if isinstance(metadata, FieldInfo):
                            layer_fields.append(metadata)
                        else:
                            issue(Code.UNSUPPORTED_SCHEMA, (), "unsupported union metadata")
                    union_fields = layer_fields + union_fields
                else:
                    break
            if union_fields:
                discriminator = FieldInfo.merge_field_infos(*union_fields).discriminator
                for field_info in union_fields:
                    if field_info.discriminator is not None and field_info.discriminator != discriminator:
                        issue(Code.INVALID_DISCRIMINATOR, (), "conflicting discriminator declarations")
            if discriminator is None:
                issue(Code.UNTAGGED_RECORD_UNION, (), "explicit discriminator required")
            elif not isinstance(discriminator, str):
                issue(Code.UNSUPPORTED_SCHEMA, (), "only string discriminators supported")
            if get_origin(annotation) not in (Union, UnionType):
                issue(Code.OPEN_TYPE, (), "closed union of command specializations required")
                continue
            tags: set[str] = set()
            for index, branch in enumerate(get_args(annotation)):
                path: tuple[CommandSchemaSegment, ...] = (CommandSchemaIndexSegment(kind=SegmentKind.BRANCH, index=index),)
                branch_aliases: set[TypeAliasType] = set()
                while isinstance(branch, TypeAliasType) and branch not in branch_aliases:
                    branch_aliases.add(branch)
                    try:
                        branch = branch.__value__
                    except NameError:
                        issue(Code.UNSUPPORTED_SCHEMA, path, "unresolved branch alias")
                        break
                if not isinstance(branch, type) or not issubclass(branch, CommandEnvelope):
                    issue(Code.INVALID_ENVELOPE, path, "nominal CommandEnvelope specialization required")
                    continue
                generic = branch.__pydantic_generic_metadata__
                if generic["origin"] is not CommandEnvelope or generic["parameters"]:
                    issue(Code.INVALID_ENVELOPE, path, "exact closed specialization required")
                if not ModelContractChecks.same_validation_config(branch.model_config, CommandEnvelope.model_config) or not ModelContractChecks.same_validators(branch, CommandEnvelope):
                    issue(Code.INVALID_ENVELOPE, path, "envelope config and validators must be preserved")
                if set(branch.model_fields) != {"kind", "command"} or not branch.model_fields["command"].is_required():
                    issue(Code.INVALID_ENVELOPE, path, "required kind and command fields expected")
                if discriminator != "kind":
                    issue(Code.INVALID_DISCRIMINATOR, path, "envelope discriminator must be kind")
                field = branch.model_fields["kind"]
                labels = get_args(field.annotation)
                if get_origin(field.annotation) is not Literal or len(labels) != 1 or not isinstance(labels[0], StrEnum) or not field.is_required():
                    issue(Code.INVALID_DISCRIMINATOR, path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name="kind"),), "one required Literal enum member required")
                elif labels[0].value in tags:
                    issue(Code.INVALID_DISCRIMINATOR, path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name="kind"),), "duplicate discriminator value")
                else:
                    tags.add(labels[0].value)
                if any(alias not in (None, "kind") for alias in (field.alias, field.validation_alias, field.serialization_alias)):
                    issue(Code.INVALID_DISCRIMINATOR, path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name="kind"),), "discriminator wire names must agree")
                payload = branch.model_fields["command"].annotation
                if not isinstance(payload, type) or not issubclass(payload, BaseModel) or payload is BaseModel:
                    issue(Code.OPEN_TYPE, path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name="command"),), "concrete payload model required")
                    continue
                self._inspect(payload, path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name="command"),), set(), issue)
        return CommandContractCheckResult(issues=errors.snapshot())

    @staticmethod
    def _inspect_metadata(metadata: object, path: tuple[CommandSchemaSegment, ...], issue: Callable[[Code, tuple[CommandSchemaSegment, ...], str], None], active: tuple[int, ...] = ()) -> None:
        if id(metadata) in active:
            issue(Code.UNSUPPORTED_SCHEMA, path, "recursive field metadata")
            return
        if callable(getattr(metadata, "__get_pydantic_core_schema__", None)):
            issue(Code.UNSUPPORTED_SCHEMA, path, "custom metadata schema")
        if isinstance(metadata, FieldInfo):
            for child in metadata.metadata:
                CommandContractVerifier._inspect_metadata(child, path, issue, active + (id(metadata),))

    @staticmethod
    def _inspect(annotation: object, path: tuple[CommandSchemaSegment, ...], active: set[type[BaseModel]], issue: Callable[[Code, tuple[CommandSchemaSegment, ...], str], None], bindings: tuple[tuple[object, object, tuple[object, ...]], ...] = (), aliases: tuple[object, ...] = (), *, registry_owner: bool = False) -> None:
        if isinstance(annotation, PydanticRecursiveRef):
            # Match Pydantic's reference identity, including generic arguments.
            # Only an active model closes a cycle; unknown references remain errors.
            if not any(get_type_ref(model) == annotation.type_ref for model in active):
                issue(Code.UNSUPPORTED_SCHEMA, path, "unresolved recursive model reference")
            return
        for parameter, concrete, argument_aliases in bindings:
            if annotation is parameter:
                remaining = tuple(pair for pair in bindings if pair[0] is not parameter)
                # Resume the argument's caller scope, not the expanded body's scope.
                CommandContractVerifier._inspect(concrete, path, active, issue, remaining, argument_aliases, registry_owner=registry_owner)
                return
        origin = get_origin(annotation)
        if isinstance(origin, TypeAliasType):
            if origin in aliases:
                issue(Code.UNSUPPORTED_SCHEMA, path, "recursive non-model alias")
                return
            arguments = get_args(annotation)
            supplied = tuple(next(((value, scope) for parameter, value, scope in bindings if argument is parameter), (argument, aliases)) for argument in arguments)
            try:
                value = origin.__value__
            except NameError:
                issue(Code.UNSUPPORTED_SCHEMA, path, "unresolved generic alias")
                return
            local_bindings = tuple((parameter, value, scope) for parameter, (value, scope) in zip(origin.__type_params__, supplied))
            outer_bindings = tuple(pair for pair in bindings if all(pair[0] is not parameter for parameter in origin.__type_params__))
            CommandContractVerifier._inspect(value, path, active, issue, local_bindings + outer_bindings, aliases + (origin,), registry_owner=registry_owner)
            return
        if isinstance(annotation, TypeAliasType):
            if annotation in aliases:
                issue(Code.UNSUPPORTED_SCHEMA, path, "recursive non-model alias")
                return
            if annotation.__type_params__:
                issue(Code.OPEN_TYPE, path, "unbound alias parameters")
                return
            try:
                value = annotation.__value__
            except NameError:
                issue(Code.UNSUPPORTED_SCHEMA, path, "unresolved alias")
                return
            CommandContractVerifier._inspect(value, path, active, issue, bindings, aliases + (annotation,), registry_owner=registry_owner)
            return
        if registry_owner:
            if not isinstance(annotation, type) or not issubclass(annotation, BaseModel) or annotation is BaseModel:
                issue(Code.OPEN_TYPE, path, "concrete registry POJO required")
                return
            generic = annotation.__pydantic_generic_metadata__
            if generic["parameters"]:
                issue(Code.OPEN_TYPE, path, "closed registry POJO required")
            # Owner identity is nominal; its fields are not part of the key payload.
            def closed(argument: object) -> bool:
                if argument is typing.Any or argument is object or isinstance(argument, TypeVar):
                    return False
                return all(closed(child) for child in get_args(argument))
            if not all(closed(argument) for argument in generic["args"]):
                issue(Code.OPEN_TYPE, path, "closed registry POJO arguments required")
            return
        if origin is RegistryKey:
            CommandContractVerifier._inspect(get_args(annotation)[0], path + (CommandSchemaIndexSegment(kind=SegmentKind.TYPE_ARGUMENT, index=0),), active, issue, bindings, aliases, registry_owner=True)
            return
        if annotation is RegistryKey:
            issue(Code.OPEN_TYPE, path, "registry owner required")
            return
        origin = get_origin(annotation)
        if origin is Annotated:
            for metadata in get_args(annotation)[1:]:
                CommandContractVerifier._inspect_metadata(metadata, path, issue)
                if not isinstance(metadata, (WireFieldPolicy, EnumWire, FieldInfo)) and type(metadata) not in (Strict, StringConstraints):
                    issue(Code.UNSUPPORTED_SCHEMA, path, "opaque annotation metadata")
            CommandContractVerifier._inspect(get_args(annotation)[0], path, active, issue, bindings, aliases)
            return
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            parameters = annotation.__pydantic_generic_metadata__["parameters"]
            if annotation is BaseModel or any(not any(parameter is bound for bound, _, _ in bindings) for parameter in parameters):
                issue(Code.OPEN_TYPE, path, "concrete model required")
                return
            for index, parameter in enumerate(parameters):
                CommandContractVerifier._inspect(parameter, path + (CommandSchemaIndexSegment(kind=SegmentKind.PARAMETER, index=index),), active, issue, bindings, aliases)
            if annotation in active:
                return
            if annotation.model_config.get("revalidate_instances") != "always":
                issue(Code.PAYLOAD_REVALIDATION_REQUIRED, path, "payload models must revalidate always")
            if any("__get_pydantic_core_schema__" in base.__dict__ for base in annotation.__mro__ if base is not BaseModel):
                issue(Code.UNSUPPORTED_SCHEMA, path, "custom schema requires explicit support")
            active.add(annotation)
            for name, field in annotation.model_fields.items():
                field_path = path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name=name),)
                for metadata in field.metadata:
                    CommandContractVerifier._inspect_metadata(metadata, field_path, issue)
                CommandContractVerifier._inspect(field.annotation, field_path, active, issue, bindings)
            active.remove(annotation)
            return
        if origin in (tuple, list, dict, set, frozenset, Union, UnionType):
            if not get_args(annotation) and annotation not in (tuple[()], typing.Tuple[()]):
                issue(Code.OPEN_TYPE, path, "container parameters required")
            for index, argument in enumerate(get_args(annotation)):
                if argument is not Ellipsis:
                    segment_kind = SegmentKind.BRANCH if origin in (Union, UnionType) else SegmentKind.TYPE_ARGUMENT
                    CommandContractVerifier._inspect(argument, path + (CommandSchemaIndexSegment(kind=segment_kind, index=index),), active, issue, bindings, aliases)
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
