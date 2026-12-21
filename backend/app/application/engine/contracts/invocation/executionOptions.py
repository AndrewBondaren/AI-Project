from dataclasses import dataclass

from app.application.engine.contracts.invocation.executionStore import ExecutionStore
from app.application.engine.contracts.invocation.inputWait import InteractionPort
from app.dataModel.engine.dag.invocations.policy import (
    DEFAULT_LEASE_SECONDS, IDENTITY_REQUIRED_BY_DEFAULT, require_positive_int,
)


@dataclass(frozen=True)
class InvocationOptions:
    store: ExecutionStore
    workers: int
    invocation_limit: int
    lease_seconds: int = DEFAULT_LEASE_SECONDS
    interaction: InteractionPort | None = None
    identity_required: bool = IDENTITY_REQUIRED_BY_DEFAULT

    def __post_init__(self) -> None:
        if type(self.identity_required) is not bool:
            raise TypeError("identity_required must be bool")
        for value in (self.workers, self.invocation_limit, self.lease_seconds):
            require_positive_int(value)
