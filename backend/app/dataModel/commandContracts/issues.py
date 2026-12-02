"""Diagnostics of explicitly declared command schemas, not runtime values."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class CommandContractIssueCode(StrEnum):
    OPEN_TYPE = "open_type"
    UNTAGGED_RECORD_UNION = "untagged_record_union"
    INVALID_DISCRIMINATOR = "invalid_discriminator"
    INVALID_ENVELOPE = "invalid_envelope"
    UNSUPPORTED_SCHEMA = "unsupported_schema"
    PAYLOAD_REVALIDATION_REQUIRED = "payload_revalidation_required"


class CommandContractIssue(BaseModel):
    model_config = ConfigDict(
        strict=True, frozen=True, extra="forbid", revalidate_instances="always"
    )

    code: CommandContractIssueCode
    declaration_name: str
    schema_path: tuple[str | int, ...]
    message: str
