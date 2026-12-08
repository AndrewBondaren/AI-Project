"""Reject ambiguous JSON before validating the fixed state schema."""

import json

from pydantic import BaseModel


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate clock JSON key")
        result[key] = value
    return result


def _reject_constant(value: str) -> object:
    raise ValueError("non-finite clock JSON token: " + value)


def decode_state[T: BaseModel](payload: str, model: type[T]) -> T:
    json.loads(payload, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant)
    return model.model_validate_json(payload, strict=True)
