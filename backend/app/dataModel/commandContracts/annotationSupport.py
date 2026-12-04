"""Trusted in-process declarations of complete owning annotations."""

from dataclasses import dataclass
from typing_extensions import TypeForm


@dataclass(frozen=True)
class RegistryKeyAnnotationSupport:
    annotation: TypeForm[object]


@dataclass(frozen=True)
class CommandAnnotationSupport:
    registry_keys: tuple[RegistryKeyAnnotationSupport, ...] = ()

    def __post_init__(self) -> None:
        if type(self.registry_keys) is not tuple:
            raise TypeError("registry_keys must be an exact tuple")
        if any(type(item) is not RegistryKeyAnnotationSupport for item in self.registry_keys):
            raise TypeError("expected exact RegistryKeyAnnotationSupport")
