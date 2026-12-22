from pydantic import BaseModel

from app.application.engine.contracts.invocation.inputWait import (
    InputWaitContract, InteractionPort, ResumeInput, WaitSpec,
)
from app.application.engine.runtime.dag.executionPlan import ExecutionPlan
from app.dataModel.engine.dag.invocations.inputWait import InputReceipt
from app.dataModel.engine.dag.invocations.record import InvocationGraph, InvocationRecord
from app.application.engine import invocationTransitions
from app.application.engine.runtime.invocations.interaction import waitAdmission, waitResponses, waitValidation


class InputWaitCoordinator:
    check_owner = staticmethod(waitAdmission.check_owner)
    event = staticmethod(waitResponses.event)
    waiting = staticmethod(waitResponses.waiting)

    @staticmethod
    def open(graph: InvocationGraph, record: InvocationRecord, spec: WaitSpec[BaseModel, BaseModel],
             declared: InputWaitContract[BaseModel, BaseModel] | None, port: InteractionPort | None) -> None:
        wait = waitAdmission.prepare_wait(graph, record, spec, declared, port)
        invocationTransitions.open_wait(graph, record, wait)

    @staticmethod
    def accept[U: BaseModel](graph: InvocationGraph, plan: ExecutionPlan, request: ResumeInput[U],
               port: InteractionPort | None) -> tuple[InputReceipt, bool]:
        prepared = waitAdmission.prepare_input(graph, plan, request, port)
        if isinstance(prepared, InputReceipt):
            return prepared, False
        wait, accepted = prepared
        invocationTransitions.consume(graph, wait, accepted)
        return accepted.receipt, True

    @staticmethod
    def restore(graph: InvocationGraph, plan: ExecutionPlan) -> None:
        if waitValidation.completed_join(graph, plan):
            invocationTransitions.unblock(graph)

