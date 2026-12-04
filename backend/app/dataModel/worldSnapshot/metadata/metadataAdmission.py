"""Snapshot-local admission of original diagnostic records before normalization."""
from enum import Enum
from typing import Iterator, Self

from pydantic import BaseModel, ConfigDict, ModelWrapValidatorHandler, model_validator

from app.dataModel.validation.immutableValue import validate_immutable
from app.dataModel.registryKey import RegistryKey


def original_models(value: object) -> Iterator[BaseModel]:
    """Visit existing records without decoding dicts or replacing their values."""
    if isinstance(value, BaseModel):
        validate_immutable(value)
        yield value
        for name in type(value).model_fields:
            yield from original_models(getattr(value, name))
    elif isinstance(value, dict):
        for child in value.values():
            yield from original_models(child)
    elif isinstance(value, (tuple, list)):
        for child in value:
            yield from original_models(child)


def check_original(value: object) -> None:
    for _ in original_models(value):
        pass


def compare_exact(original: object, checked: object) -> None:
    if type(original) is not type(checked):
        raise ValueError("diagnostic normalization changed an original runtime type")
    if isinstance(original, BaseModel) and isinstance(checked, BaseModel):
        validate_immutable(original)
        validate_immutable(checked)
        for name in type(original).model_fields:
            compare_exact(getattr(original, name), getattr(checked, name))
    elif isinstance(original, tuple) and isinstance(checked, tuple):
        if len(original) != len(checked):
            raise ValueError("diagnostic normalization changed tuple length")
        for left, right in zip(original, checked, strict=True):
            compare_exact(left, right)
    elif isinstance(original, Enum):
        if original is not checked:
            raise ValueError("diagnostic normalization changed enum member")
    elif original is None or type(original) in (str, bytes, bool, int, float, RegistryKey):
        if original != checked:
            raise ValueError("diagnostic normalization changed a value")
    else:
        raise ValueError("unsupported diagnostic payload")


def compare_original_models(original: object, checked: object) -> None:
    if isinstance(original, BaseModel):
        compare_exact(original, checked)
    elif isinstance(original, dict) and isinstance(checked, BaseModel):
        for name, child in original.items():
            if name in type(checked).model_fields:
                compare_original_models(child, getattr(checked, name))
    elif isinstance(original, (tuple, list)) and isinstance(checked, tuple):
        for left, right in zip(original, checked, strict=True):
            compare_original_models(left, right)


def exact_roster(value: object, roster: tuple[type[BaseModel], ...]) -> object:
    if isinstance(value, BaseModel) and type(value) not in roster:
        raise ValueError("diagnostic class is not in the owning roster")
    check_original(value)
    return value


class SnapshotDiagnosticRecord(BaseModel):
    """Mechanical exact-record boundary; semantic checks belong to owning models."""
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")

    @classmethod
    def _check_original(cls, value: object) -> None:
        check_original(value)

    @model_validator(mode="wrap")
    @classmethod
    def original_record(cls, value: object, handler: ModelWrapValidatorHandler[Self]) -> Self:
        if isinstance(value, BaseModel) and type(value) is not cls:
            raise ValueError("foreign diagnostic class")
        cls._check_original(value)
        result = handler(value)
        validate_immutable(result)
        compare_original_models(value, result)
        return result
