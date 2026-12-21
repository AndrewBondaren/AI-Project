from collections.abc import Callable
from dataclasses import dataclass
from typing import NewType

from pydantic import BaseModel, TypeAdapter, ValidationError

from app.application.engine.contracts.invocation.inputWait import WaitInput
from app.application.engine.contracts.invocation.callTarget import CallTarget, TargetSignature
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.engine.dag.identity import CallKey, CallKeyValue


_CALL_KEY = TypeAdapter[CallKey](CallKeyValue)
RequestIndex = NewType("RequestIndex", int)


@dataclass(frozen=True)
class Complete[O: BaseModel]:
    output: O


@dataclass(frozen=True)
class Commit[O: BaseModel](Complete[O]):
    """Provisional output pending confirmation of physical commit."""


@dataclass(frozen=True)
class Rollback[O: BaseModel](Complete[O]):
    """Provisional output pending confirmation of physical rollback."""


@dataclass(frozen=True)
class Dispatch:
    key: CallKey
    target: TargetSignature
    input: BaseModel

    def __post_init__(self) -> None:
        _CALL_KEY.validate_python(self.key)
        if not isinstance(self.input, self.target.input_type):
            raise TypeError("call input does not match target")


@dataclass(frozen=True)
class CallRequest[I: BaseModel, O: BaseModel, E: NodeError](Dispatch):
    key: CallKey
    target: CallTarget[I, O, E]
    input: I


@dataclass(frozen=True)
class SuspendedCall[S: BaseModel](Dispatch):
    state: S


@dataclass(frozen=True)
class Call[I: BaseModel, O: BaseModel, E: NodeError, S: BaseModel](SuspendedCall[S]):
    target: CallTarget[I, O, E]
    input: I


@dataclass(frozen=True)
class CallGroup[S: BaseModel]:
    requests: tuple[Dispatch, ...]
    state: S

    def __post_init__(self) -> None:
        validate_requests(self.requests)


def validate_requests(requests: tuple[Dispatch, ...], *,
                      report: Callable[[RequestIndex | None, str, str], None] | None = None) -> None:
    if type(requests) is not tuple:
        raise TypeError("requests must be an immutable tuple")
    message = "call group requires nonempty requests with distinct keys"
    if not requests:
        if report is None:
            raise ValueError(message)
        report(None, "empty_group", message)
    keys: set[CallKey] = set()
    for index, request in enumerate(requests):
        try:
            key = _CALL_KEY.validate_python(request.key)
        except ValidationError as exc:
            if report is None:
                raise
            for error in exc.errors(include_input=False):
                report(RequestIndex(index), error["type"], error["msg"])
            continue
        if key in keys:
            if report is None:
                raise ValueError(message)
            report(RequestIndex(index), "duplicate_key", message)
        keys.add(key)


type NodeStep[O: BaseModel, S: BaseModel] = Complete[O] | SuspendedCall[S] | CallGroup[S] | WaitInput[S, BaseModel, BaseModel]
