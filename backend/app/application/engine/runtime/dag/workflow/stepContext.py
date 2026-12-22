"""Bind an invocation's admitted input and continuation to one attempt."""

from pydantic import BaseModel

from app.application.engine.contracts.invocation.resumeEvent import ResumeEvent
from app.application.engine.runtime.invocations.inputWaitCoordinator import InputWaitCoordinator
from app.application.engine.runtime.invocations.invocationCoordinator import InvocationCoordinator
from app.dataModel.engine.dag.invocations.record import InvocationRecord, InvocationSlot


class StepContext:
    def __init__(self, owner: InvocationCoordinator, record: InvocationRecord) -> None:
        self.owner = owner
        self.record = record
        self.view = owner.view(record)
        contract = owner.plan.registrations[record.node_id].contract
        self.input = owner.payload(record, InvocationSlot.INPUT, contract.input_type) if record.input is not None else None

    def resume(self, state_type: type[BaseModel]) -> tuple[BaseModel | None, ResumeEvent | None]:
        if self.record.continuation is None:
            return None, None
        state = self.owner.payload(self.record, InvocationSlot.CONTINUATION, state_type)
        event = InputWaitCoordinator.event(self.owner.graph, self.owner.plan, self.record)
        return state, event or self.owner.event(self.record)


class AttemptInput:
    def __init__(self, context: StepContext) -> None:
        self.context = context
        self.prepared: BaseModel | None = None

    def capture(self, value: BaseModel) -> None:
        context = self.context
        if context.owner.protected is not None and context.input is None:
            context.owner.prepare(context.record, value)
        self.prepared = value
