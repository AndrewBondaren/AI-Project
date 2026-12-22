"""Canonical wire representation for input waits and accepted replies."""

import json

from pydantic import BaseModel

from app.application.engine.runtime.invocations.valueProjection import project
from app.dataModel.validation.immutableValue import validate_immutable


def _wire(value: BaseModel) -> str:
    wire = value.model_dump_json(round_trip=True)
    return json.dumps(json.loads(wire), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def decode[T: BaseModel](wire: str, expected: type[T]) -> T:
    value = expected.model_validate_json(wire)
    validate_immutable(value)
    if _wire(value) != wire:
        raise ValueError("interaction payload changed during restore")
    return value


def encode(value: BaseModel, expected: type[BaseModel]) -> str:
    if type(value) is not expected:
        raise TypeError("interaction payload differs from its declared type")
    validate_immutable(value)
    source = project(value, expected)
    wire = _wire(value)
    restored = decode(wire, expected)
    if project(restored, expected) != source or project(value, expected) != source:
        raise ValueError("interaction codec changed the admitted value")
    return wire
