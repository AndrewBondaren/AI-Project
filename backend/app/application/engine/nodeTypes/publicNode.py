# pyright: strict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import Enum
from inspect import getattr_static
from types import MethodType
from typing import ClassVar, TypeGuard

from pydantic import BaseModel

from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.identity import DomainId


class PublicAccess(Enum):
    READ = "read"
    WRITE = "write"


class PublicUsage(Enum):
    STANDALONE = "standalone"
    TRANSACTION = "transaction"
    BOTH = "both"


class _MethodSlot[I: BaseModel]:
    """A frozen dataclass still writes its fields on a second __init__."""

    __slots__ = ("_public_method",)
    _public_method: Callable[[I], Awaitable[object]]

    def _read(self) -> Callable[[I], Awaitable[object]]:
        return object.__getattribute__(self, "_public_method")

    def _bind(self, method: Callable[[I], Awaitable[object]]) -> None:
        try:
            object.__getattribute__(self, "_public_method")
        except AttributeError:
            object.__setattr__(self, "_public_method", method)
            return
        raise TypeError("public method already bound")

    public_method = property(_read, _bind)


@dataclass(frozen=True, kw_only=True)
class _PublicBinding[I: BaseModel](_MethodSlot[I]):
    public_method: Callable[[I], Awaitable[object]] = field(repr=False)
    _public_method: Callable[[I], Awaitable[object]] = field(init=False, repr=False, compare=False)


# Dataclasses collect fields in reverse MRO. Bind before writing any scheduling fields.
@dataclass(frozen=True, kw_only=True)
class PublicNode[I: BaseModel, O: BaseModel, E: NodeError](PythonNode[I, O, E], _PublicBinding[I]):
    domain: ClassVar[DomainId]
    access: ClassVar[PublicAccess]
    usage: ClassVar[PublicUsage]


def is_bound_method(value: object) -> TypeGuard[MethodType]:
    # isinstance also accepts proxies that advertise a synthetic __class__.
    return type(value) is MethodType


def stored_public_method(node: object) -> MethodType:
    cls = type(node)
    if (cls.__getattribute__ is not object.__getattribute__
            or getattr_static(cls, "public_method") is not getattr_static(_MethodSlot, "public_method")
            or getattr_static(cls, "_public_method") is not getattr_static(_MethodSlot, "_public_method")):
        raise TypeError("public method must be stored on the request-local node")
    try:
        method = object.__getattribute__(node, "_public_method")
    except AttributeError as exc:
        raise TypeError("missing public method") from exc
    if not is_bound_method(method):
        raise TypeError("expected a bound public method")
    return method
