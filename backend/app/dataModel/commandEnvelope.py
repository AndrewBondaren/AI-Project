"""Nominal command wrapper; operation meanings belong to the declaring domain."""

import json
from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, ModelWrapValidatorHandler, ValidationInfo, ValidatorFunctionWrapHandler, field_validator, model_validator

from app.dataModel.annotationPolicy import WireFieldPolicy


class CommandEnvelope[K: StrEnum, C: BaseModel](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")

    kind: Annotated[K, WireFieldPolicy.STRICT_ON_WIRE]
    command: Annotated[C, WireFieldPolicy.STRICT_ON_WIRE]

    @model_validator(mode="wrap")
    @classmethod
    def _exact_envelope(cls, value: object, handler: ModelWrapValidatorHandler[Self]) -> Self:
        if isinstance(value, BaseModel):
            if type(value) is not cls:
                raise ValueError("expected exact command envelope specialization")
        elif not isinstance(value, dict):
            raise ValueError("expected command envelope or dict")
        return handler(value)

    @field_validator("command", mode="wrap")
    @classmethod
    def _exact_payload(cls, value: object, handler: ValidatorFunctionWrapHandler, info: ValidationInfo) -> object:
        payload = cls.model_fields["command"].annotation
        if not isinstance(payload, type) or not issubclass(payload, BaseModel) or payload is BaseModel:
            raise ValueError("command requires a concrete payload model")
        if info.mode == "json":
            return payload.model_validate_json(json.dumps(value), strict=True, context=info.context)
        if isinstance(value, BaseModel):
            if type(value) is not payload:
                raise ValueError("expected exact command payload type")
        elif not isinstance(value, dict):
            raise ValueError("expected command payload or dict")
        return handler(value)
