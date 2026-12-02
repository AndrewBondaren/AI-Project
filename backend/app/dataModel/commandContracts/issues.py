"""Diagnostics of explicitly declared command schemas, not runtime values."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr


class CommandContractIssueCode(StrEnum):
    OPEN_TYPE = "open_type"
    UNTAGGED_RECORD_UNION = "untagged_record_union"
    INVALID_DISCRIMINATOR = "invalid_discriminator"
    INVALID_ENVELOPE = "invalid_envelope"
    UNSUPPORTED_SCHEMA = "unsupported_schema"
    PAYLOAD_REVALIDATION_REQUIRED = "payload_revalidation_required"


class CommandSchemaSegmentKind(StrEnum):
    FIELD = "field"
    BRANCH = "branch"
    TYPE_ARGUMENT = "type_argument"
    PARAMETER = "parameter"


class CommandSchemaFieldSegment(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")

    kind: Literal[CommandSchemaSegmentKind.FIELD]
    name: Annotated[StrictStr, Field(min_length=1)]


class CommandSchemaIndexSegment(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")

    kind: Literal[CommandSchemaSegmentKind.BRANCH, CommandSchemaSegmentKind.TYPE_ARGUMENT, CommandSchemaSegmentKind.PARAMETER]
    index: Annotated[StrictInt, Field(ge=0)]


type CommandSchemaSegment = Annotated[
    CommandSchemaFieldSegment | CommandSchemaIndexSegment, Field(discriminator="kind")
]


class CommandContractIssue(BaseModel):
    """Typed traversal address; correspondence to the declaration is verified by its producer."""
    model_config = ConfigDict(
        strict=True, frozen=True, extra="forbid", revalidate_instances="always"
    )

    code: CommandContractIssueCode
    declaration_name: Annotated[StrictStr, Field(min_length=1)]
    schema_path: tuple[CommandSchemaSegment, ...]
    message: Annotated[StrictStr, Field(min_length=1)]
