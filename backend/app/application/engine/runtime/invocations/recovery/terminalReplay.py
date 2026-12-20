from pydantic import BaseModel

from app.application.engine.contracts.executionBindings import ResolveResult
from app.application.engine.contracts.invocation.executionStore import Checkpoint, RestoreFailure
from app.application.engine.contracts.invocation.inputWait import Failed
from app.application.engine.runtime.invocations.protectedResponse import ProtectedFailure, ProtectedResponse, response_codec
from app.dataModel.engine.dag.identity import ExecutionId
from app.dataModel.engine.dag.invocations.record import FailedOutcome


def terminal_result[O: BaseModel](
    saved: Checkpoint, execution_id: ExecutionId, response_type: type[O],
    *, protected: ProtectedResponse[O] | ProtectedFailure | None = None,
) -> ResolveResult[O] | Failed:
    intent = saved.stop_intent
    if intent is None or intent.execution_id != execution_id or saved.final_revision != intent.stop_revision + 1:
        raise RestoreFailure("invalid finalized execution")
    if isinstance(intent.outcome, FailedOutcome):
        if protected is not None:
            if not isinstance(protected, ProtectedFailure):
                raise RestoreFailure("protected outcome changed to failure")
            protected.verify(execution_id, intent.outcome.diagnostic)
        return Failed(intent.outcome.diagnostic)
    if protected is not None:
        if isinstance(protected, ProtectedFailure):
            raise RestoreFailure("protected outcome changed to completion")
        return protected.decode(execution_id, intent.outcome.result_json, response_type)
    try:
        return response_codec(response_type).validate_json(intent.outcome.result_json)
    except ValueError as exc:
        raise RestoreFailure("invalid final response") from exc
