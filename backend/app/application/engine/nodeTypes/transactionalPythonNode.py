# pyright: strict
from abc import abstractmethod
from typing import ClassVar

from pydantic import BaseModel

from app.application.engine.contracts.invocation.nodeStep import Commit, Rollback, SuspendedCall
from app.application.engine.contracts.invocation.resumeEvent import ResumeEvent
from app.application.engine.contracts.invocation.transactionGroup import TransactionGroup
from app.application.engine.nodeTypes.resumablePythonNode import ResumablePythonNode
from app.dataModel.engine.dag.errors.nodeError import NodeError


type TransactionStep[O: BaseModel, S: BaseModel] = SuspendedCall[S] | Commit[O] | Rollback[O]


class TransactionalPythonNode[I: BaseModel, O: BaseModel, E: NodeError, S: BaseModel](
    ResumablePythonNode[I, O, E, S]
):
    owner: ClassVar[TransactionGroup]
    participants: ClassVar[tuple[TransactionGroup, ...]]

    @abstractmethod
    async def start(self, input: I) -> TransactionStep[O, S]: ...

    @abstractmethod
    async def resume(self, state: S, event: ResumeEvent) -> TransactionStep[O, S]: ...
