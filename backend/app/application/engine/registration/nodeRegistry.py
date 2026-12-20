"""Explicit typed registry. Importing it never registers production nodes."""

from collections.abc import Callable
from dataclasses import replace
from typing import cast, overload

from pydantic import BaseModel, TypeAdapter

from app.dataModel.engine.dag.errors.nodeError import NodeError

from app.application.engine.contracts.nodeContract import NodeContract
from app.application.engine.contracts.invocation.continuationContract import ContinuationContract
from app.application.engine.contracts.invocation.transactionGroup import TransactionGroup
from app.application.engine.contracts.pythonExecutor import PythonExecutor
from app.application.engine.nodeTypes.baseNode import BaseNode
from app.application.engine.nodeTypes.llmNode import LLMNode
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.application.engine.nodeTypes.pythonNode import PythonNode
from app.application.engine.nodeTypes.publicNode import PublicNode
from app.application.engine.nodeTypes.transactionalPythonNode import TransactionalPythonNode
from app.application.engine.nodeTypes.support.nodeKind import NodeKind
from app.application.engine.registration.nodeRegistration import (
    NodeRegistration, PublicNodeRegistration, TransactionNodeRegistration, check_node_class, transaction_only,
)
from app.dataModel.engine.dag.identity import NodeId, NodeIdValue


def _check_binding(contract: object, executor_cls: object, kind: NodeKind) -> None:
    if not isinstance(contract, NodeContract):
        raise TypeError("NodeContract is mandatory")
    if kind is NodeKind.PYTHON:
        if not isinstance(executor_cls, type) or not callable(getattr(executor_cls, "execute", None)):
            raise TypeError("Python registration requires an executor class")


class NodeRegistry:
    def __init__(self) -> None:
        self._nodes: dict[NodeId, object] = {}

    def register_python[I: BaseModel, O: BaseModel, E: NodeError, Service, Result](
        self, node_cls: type[PythonNode[I, O, E]], executor_cls: type[PythonExecutor],
        contract: NodeContract[I, O, E], *,
        declaration: PublicNodeRegistration[I, O, E, Service, Result] | None = None,
    ) -> type[PythonNode[I, O, E]]:
        self._register(node_cls, NodeKind.PYTHON, contract, executor_cls, declaration=declaration)
        return node_cls

    @overload
    def register_resumable[I: BaseModel, O: BaseModel, E: NodeError, S: BaseModel](
        self, node_cls: type[TransactionalPythonNode[I, O, E, S]], executor_cls: type[PythonExecutor],
        contract: NodeContract[I, O, E],
    ) -> NodeContract[I, O, E]: ...

    @overload
    def register_resumable[I: BaseModel, O: BaseModel, E: NodeError, S: BaseModel](
        self, node_cls: type[ResumablePythonNode[I, O, E, S]], executor_cls: type[PythonExecutor],
        contract: NodeContract[I, O, E],
    ) -> NodeContract[I, O, E] | None: ...

    def register_resumable[I: BaseModel, O: BaseModel, E: NodeError, S: BaseModel](
        self, node_cls: type[ResumablePythonNode[I, O, E, S]], executor_cls: type[PythonExecutor],
        contract: NodeContract[I, O, E],
    ) -> NodeContract[I, O, E] | None:
        if contract.continuation is None:
            raise TypeError("resumable node requires a continuation contract")
        if issubclass(node_cls, TransactionalPythonNode):
            if type(contract.continuation) is not ContinuationContract:
                raise TypeError("transactional node requires a continuation contract")
            if contract.calls or contract.input_wait or contract.retry_policy is not None or contract.error_policy is not None:
                raise TypeError("transactional calls come only from groups; wait, retry and gate are forbidden")
            if (type(getattr(node_cls, "owner", None)) is not TransactionGroup
                    or type(getattr(node_cls, "participants", None)) is not tuple):
                raise TypeError("expected one transaction owner and a tuple of participants")
            groups = (node_cls.owner, *node_cls.participants)
            if any(type(group) is not TransactionGroup for group in groups):
                raise TypeError("invalid transaction participant")
            if len({group.domain for group in groups}) != len(groups):
                raise ValueError("duplicate transaction domain")
            contract = replace(contract, calls=tuple(t for group in groups for t in group.targets))
        self._register(node_cls, NodeKind.PYTHON, contract, executor_cls, resumable=True)
        return contract if issubclass(node_cls, TransactionalPythonNode) else None

    def register_llm[I: BaseModel, O: BaseModel, E: NodeError](
        self, node_cls: type[LLMNode[I, O, E]], contract: NodeContract[I, O, E],
    ) -> type[LLMNode[I, O, E]]:
        self._register(node_cls, NodeKind.LLM, contract, None)
        return node_cls

    def _register[I: BaseModel, O: BaseModel, E: NodeError](
        self, node_cls: type[BaseNode[I, O, E]], kind: NodeKind,
        contract: NodeContract[I, O, E], executor_cls: type[PythonExecutor] | None,
        *, resumable: bool = False, declaration: NodeRegistration[I, O, E] | None = None,
    ) -> None:
        check_node_class(node_cls, kind, resumable)
        _check_binding(contract, executor_cls, kind)
        node_id = TypeAdapter[NodeId](NodeIdValue).validate_python(getattr(node_cls, "id", None))
        if node_id in self._nodes:
            raise ValueError(f"Node '{node_id}' is already registered")
        registered_class = node_cls
        if issubclass(node_cls, PublicNode):
            if contract.calls or contract.continuation or contract.input_wait:
                raise TypeError("public adapter must be a leaf")
            if (declaration is None or declaration.node_cls is not node_cls
                    or declaration.node_id != node_id or declaration.kind is not kind
                    or declaration.contract is not contract or declaration.executor_cls is not executor_cls
                    or type(declaration) is not PublicNodeRegistration):
                raise TypeError("expected the exact public binding")
        elif declaration is not None:
            raise TypeError("unexpected public declaration")
        elif issubclass(node_cls, TransactionalPythonNode):
            declaration = TransactionNodeRegistration(node_id, registered_class, kind, contract, executor_cls,
                                                      owner=node_cls.owner, participants=node_cls.participants)
        self._nodes[node_id] = declaration or NodeRegistration(node_id, registered_class, kind, contract, executor_cls)

    def standard_registrations(self) -> tuple[NodeRegistration[BaseModel, BaseModel, NodeError], ...]:
        return tuple(reg for reg in self.graph_registrations() if not transaction_only(reg.node_cls))

    def get[I: BaseModel, O: BaseModel, E: NodeError](
        self, node_id: NodeId, contract: NodeContract[I, O, E],
    ) -> NodeRegistration[I, O, E]:
        entry = self._nodes[node_id]
        # Only _register writes this private heterogeneous store. The exact
        # contract identity witnesses I/O before restoring the generic type.
        erased = cast(NodeRegistration[BaseModel, BaseModel, NodeError], entry)
        if erased.contract is not contract:
            raise TypeError(f"contract does not match registered binding '{node_id}'")
        return cast(NodeRegistration[I, O, E], entry)

    def ids(self) -> tuple[NodeId, ...]:
        return tuple(self._nodes)

    def graph_registrations(self) -> tuple[NodeRegistration[BaseModel, BaseModel, NodeError], ...]:
        """Internal metadata snapshot for compilation, never an Output read API.

        Only _register writes this store. Heterogeneous I/O are erased here;
        callers use get(node_id, contract) when they need concrete I/O types.
        """
        return tuple(cast(NodeRegistration[BaseModel, BaseModel, NodeError], entry) for entry in self._nodes.values())


def register_python[I: BaseModel, O: BaseModel, E: NodeError](
    executor_cls: type[PythonExecutor], contract: NodeContract[I, O, E], *, registry: NodeRegistry,
) -> Callable[[type[PythonNode[I, O, E]]], type[PythonNode[I, O, E]]]:
    def decorate(node_cls: type[PythonNode[I, O, E]]) -> type[PythonNode[I, O, E]]:
        return registry.register_python(node_cls, executor_cls, contract)
    return decorate


def register_llm[I: BaseModel, O: BaseModel, E: NodeError](
    contract: NodeContract[I, O, E], *, registry: NodeRegistry,
) -> Callable[[type[LLMNode[I, O, E]]], type[LLMNode[I, O, E]]]:
    def decorate(node_cls: type[LLMNode[I, O, E]]) -> type[LLMNode[I, O, E]]:
        return registry.register_llm(node_cls, contract)
    return decorate
