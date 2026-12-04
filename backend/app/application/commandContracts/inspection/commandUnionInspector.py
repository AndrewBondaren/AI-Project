"""Command envelope union schema rules and diagnostic aggregation."""
from enum import StrEnum
from types import UnionType
from typing import Annotated, Literal, TypeAliasType, Union, get_args, get_origin

from pydantic import BaseModel
from pydantic.fields import FieldInfo

from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.validation.modelContractChecks import ModelContractChecks
from app.dataModel.commandContracts.check import CommandContractCheck, CommandContractCheckResult
from app.dataModel.commandContracts.issues import CommandContractIssue, CommandContractIssueCode as Code
from app.dataModel.commandContracts.issues import (
    CommandSchemaSegment, CommandSchemaFieldSegment, CommandSchemaIndexSegment,
    CommandSchemaSegmentKind as SegmentKind,
)
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper

from .payloadInspector import PayloadInspector
from ..schema.types import PreparedAnnotationSupport
from ..schema.aliasResolution import expand_alias

class CommandUnionInspector:
    def __init__(self, support: PreparedAnnotationSupport) -> None:
        self._support = support

    def inspect(self, request: CommandContractCheck) -> CommandContractCheckResult:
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
                        expanded = expand_alias(annotation)
                        if expanded is not None:
                            annotation = expanded.annotation
                    except ValueError:
                        issue(Code.UNSUPPORTED_SCHEMA, (), "unresolved alias")
                        break
                elif get_origin(annotation) is Annotated:
                    args = get_args(annotation)
                    annotation = args[0]
                    layer_fields: list[FieldInfo] = []
                    for metadata in args[1:]:
                        PayloadInspector.inspect_metadata(metadata, (), issue)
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
                        expanded = expand_alias(branch)
                        if expanded is not None:
                            branch = expanded.annotation
                    except ValueError:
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
                PayloadInspector.inspect(payload, path + (CommandSchemaFieldSegment(kind=SegmentKind.FIELD, name="command"),), set(), issue, supported=self._support.signatures)
        return CommandContractCheckResult(issues=errors.snapshot())
