from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from types import FunctionType, MethodType
from typing import Generic, Protocol, TypeVar, cast, runtime_checkable

from pydantic import BaseModel, TypeAdapter

from app.dataModel.engine.dag.errors.nodeError import NodeError

from app.application.engine.contracts.invocation.transactionGroup import TransactionGroup
from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.contracts.pythonExecutor import PythonExecutor
from app.application.engine.nodeTypes.baseNode import BaseNode
from app.application.engine.nodeTypes.llmNode import LLMNode
from app.application.engine.nodeTypes.publicNode import (
    PublicAccess, PublicNode, PublicUsage, is_bound_method, stored_public_method,
)
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.nodeTypes.transactionalPythonNode import TransactionalPythonNode
from app.application.engine.nodeTypes.support.nodeKind import NodeKind
from app.dataModel.engine.dag.identity import DomainId, DomainIdValue, NodeId

I = TypeVar("I", bound=BaseModel)
O = TypeVar("O", bound=BaseModel)
E = TypeVar("E", bound=NodeError)


@runtime_checkable
class PublicBindings(Protocol):
    def public_service(self, node_id: NodeId) -> object: ...


def transaction_only(cls: type) -> bool:
    return issubclass(cls, TransactionalPythonNode) or (
        issubclass(cls, PublicNode) and cls.usage is PublicUsage.TRANSACTION
    )


def check_node_class(value: object, kind: NodeKind, resumable: bool) -> None:
    expected = LLMNode if kind is NodeKind.LLM else ResumablePythonNode if resumable else PythonNode
    if not isinstance(value, type) or not issubclass(value, expected):
        raise TypeError(f"{kind.value} registration requires a {expected.__name__} class")
    if issubclass(value, PythonNode) and issubclass(value, ResumablePythonNode):
        raise TypeError("mixed Python node roles")
    if issubclass(value, LLMNode) and issubclass(value, (PublicNode, TransactionalPythonNode)):
        raise TypeError("mixed LLM and protected Python roles")


@dataclass(frozen=True)
class NodeRegistration(Generic[I, O, E]):
    node_id: NodeId
    node_cls: type[BaseNode[I, O, E]]
    kind: NodeKind
    contract: NodeContract[I, O, E]
    executor_cls: type[PythonExecutor] | None = None

    def require_standard(self) -> None:
        if transaction_only(self.node_cls):
            raise TypeError("transactional execution requires mode B")

    def validate_node(self, node: object) -> BaseNode[I, O, E]:
        """Admission of a request-local factory result, without constructing it."""
        concrete = type(node)
        if not isinstance(node, self.node_cls):
            raise TypeError(f"factory returned a node outside binding '{self.node_id}'")
        if concrete is not self.node_cls:
            check_node_class(concrete, self.kind, issubclass(self.node_cls, ResumablePythonNode))
            if isinstance(node, (PublicNode, TransactionalPythonNode)):
                raise TypeError("factory changed the protected node class")
        if isinstance(node, PublicNode) and not isinstance(self, PublicNodeRegistration):
            raise TypeError("public node lost its method registration")
        # Generic erasure is confined to this checked admission boundary.
        admitted = cast(BaseNode[I, O, E], node)
        if admitted.id != self.node_id:
            raise TypeError(f"factory returned a node outside binding '{self.node_id}'")
        return admitted

    def validate_binding(self, node: object) -> tuple[BaseNode[I, O, E], MethodType | None]:
        """Return the admitted node and the exact method checked in this admission."""
        return self.validate_node(node), None

    def validate_factory(self, node: object, bindings: object) -> tuple[BaseNode[I, O, E], MethodType | None]:
        return self.validate_binding(node)


@dataclass(frozen=True, kw_only=True)
class TransactionNodeRegistration[In: BaseModel, Out: BaseModel, Err: NodeError](NodeRegistration[In, Out, Err]):
    owner: TransactionGroup
    participants: tuple[TransactionGroup, ...]

    def validate_node(self, node: object) -> BaseNode[In, Out, Err]:
        admitted = super().validate_node(node)
        if (not isinstance(node, TransactionalPythonNode)
                or node.owner is not self.owner or node.participants is not self.participants):
            raise TypeError("transaction groups changed after registration")
        return admitted


@dataclass(frozen=True, kw_only=True)
class PublicNodeRegistration[In: BaseModel, Out: BaseModel, Err: NodeError, Service, Result](
    NodeRegistration[In, Out, Err]
):
    method: Callable[[Service, In], Awaitable[Result]]
    domain: DomainId = field(init=False)
    access: PublicAccess = field(init=False)
    usage: PublicUsage = field(init=False)
    _execute: object = field(init=False, repr=False)

    def __post_init__(self) -> None:
        cls = self.node_cls
        if not issubclass(cls, PublicNode) or type(self.method) is not FunctionType:
            raise TypeError("public binding requires a PublicNode and an unbound Python method")
        domain = TypeAdapter[DomainId](DomainIdValue).validate_python(getattr(cls, "domain", None))
        if type(getattr(cls, "access", None)) is not PublicAccess or type(getattr(cls, "usage", None)) is not PublicUsage:
            raise TypeError("public binding requires explicit access and usage")
        object.__setattr__(self, "domain", domain)
        object.__setattr__(self, "access", cls.access)
        object.__setattr__(self, "usage", cls.usage)
        object.__setattr__(self, "_execute", cls.execute)

    def bind(self, registration: object, service: Service,
             method: Callable[[In], Awaitable[Result]]) -> Callable[[In], Awaitable[Result]]:
        if registration is not self:
            raise TypeError("unexpected public registration")
        if not is_bound_method(method) or method.__self__ is not service or method.__func__ is not self.method:
            raise TypeError("unexpected public service or method")
        return method

    def validate_binding(self, node: object) -> tuple[PublicNode[In, Out, Err], MethodType]:
        admitted = super().validate_node(node)
        if not isinstance(admitted, PublicNode):
            raise TypeError("missing public adapter")
        if (admitted.domain, admitted.access, admitted.usage) != (self.domain, self.access, self.usage):
            raise TypeError("public declaration changed")
        execute = admitted.execute
        if (not is_bound_method(execute) or execute.__func__ is not self._execute
                or execute.__self__ is not admitted):
            raise TypeError("public adapter changed")
        method = stored_public_method(admitted)
        if method.__func__ is not self.method:
            raise TypeError("public method changed")
        return admitted, method

    def validate_node(self, node: object) -> BaseNode[In, Out, Err]:
        admitted, _ = self.validate_binding(node)
        return admitted

    def validate_factory(self, node: object, bindings: object) -> tuple[PublicNode[In, Out, Err], MethodType]:
        if not isinstance(bindings, PublicBindings):
            raise TypeError("missing request-local public service")
        expected = bindings.public_service(self.node_id)
        admitted, method = self.validate_binding(node)
        if method.__self__ is not expected:
            raise TypeError("unexpected public service or method")
        return admitted, method
