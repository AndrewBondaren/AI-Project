from dataclasses import dataclass

from pydantic import TypeAdapter

from app.application.engine.contracts.invocation.callTarget import CallTarget, TargetSignature
from app.dataModel.engine.dag.identity import DomainId, DomainIdValue


@dataclass(frozen=True)
class TransactionGroup:
    domain: DomainId
    targets: tuple[TargetSignature, ...]

    def __post_init__(self) -> None:
        TypeAdapter[DomainId](DomainIdValue).validate_python(self.domain)
        if type(self.targets) is not tuple or not all(isinstance(t, CallTarget) for t in self.targets):
            raise TypeError("transaction group requires an immutable tuple of CallTarget declarations")
