"""Shared defaults and strict scalar admission for invocation execution."""

from typing import Final

from pydantic import PositiveInt, TypeAdapter


IDENTITY_REQUIRED_BY_DEFAULT: Final[bool] = False
DEFAULT_LEASE_SECONDS: Final[int] = 300
_POSITIVE_INTEGER = TypeAdapter[int](PositiveInt)


def require_positive_int(value: int) -> int:
    return _POSITIVE_INTEGER.validate_python(value, strict=True)
