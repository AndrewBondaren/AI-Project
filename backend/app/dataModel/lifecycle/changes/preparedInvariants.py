"""Structural coherence of a successful prepared result, not storage admission."""

from typing import Protocol, runtime_checkable
from pydantic import BaseModel

from app.dataModel.lifecycle.changes.participant import ParticipantTransition
from app.dataModel.lifecycle.operations.intents import LifecycleCreate, LifecycleEnd, LifecycleReactivate
from app.dataModel.lifecycle.lifecycleReplacement import LifecycleReplacement
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef

from app.dataModel.lifecycle.operations.kind import LifecycleOperation as Op
from app.dataModel.lifecycle.reads.facts import AbsentLifecycle, PresentLifecycle


type _Intent[T, R: BaseModel] = LifecycleCreate[T, R] | LifecycleEnd[T, R] | LifecycleReactivate[T, R] | LifecycleReplacement[T, R]


@runtime_checkable
class _Reason(Protocol):
    @property
    def operation(self) -> Op: ...


class _Transition[T, R: BaseModel](Protocol):
    @property
    def intent(self) -> _Intent[T, R]: ...
    @property
    def participants(self) -> tuple[ParticipantTransition[T], ...]: ...


class _Prepared[T, R: BaseModel](Protocol):
    @property
    def base(self) -> WorldPublicationRef: ...
    @property
    def transition(self) -> _Transition[T, R]: ...


def validate_prepared[T, R: BaseModel](prepared: _Prepared[T, R]) -> None:
    intent = prepared.transition.intent
    if not isinstance(intent.reason, _Reason) or intent.reason.operation is not intent.operation:
        raise ValueError("successful transition reason.operation must match intent.operation")
    participants = prepared.transition.participants
    refs = intent.predecessors + intent.successors if isinstance(intent, LifecycleReplacement) else (intent.entity,)
    if len(set(refs)) != len(refs) or len(participants) != len(refs):
        raise ValueError("successful transition must have one participant per distinct intent entity")
    if prepared.base.active_timeline_id is None:
        raise ValueError("successful transition requires a captured timeline")
    for index, (ref, participant) in enumerate(zip(refs, participants, strict=True)):
        if participant.after.entity != ref:
            raise ValueError("participant order/identity must follow the intent")
        before = participant.before
        if isinstance(before, PresentLifecycle) and before.state.last_transition.world_uid != prepared.base.world_uid:
            raise ValueError("before state references a transition from another world")
        before_ref = before.state.entity if isinstance(before, PresentLifecycle) else before.entity
        if before_ref != ref:
            raise ValueError("participant before/after identities differ")
        creates = intent.operation is Op.CREATE or (isinstance(intent, LifecycleReplacement) and index >= len(intent.predecessors))
        if creates and not isinstance(before, AbsentLifecycle):
            raise ValueError("successful creation requires an absent before state")
        if not creates:
            if not isinstance(before, PresentLifecycle) or before.state.active is (intent.operation is Op.REACTIVATE):
                raise ValueError("successful transition has an invalid before activity")
        expected_active = creates or intent.operation is Op.REACTIVATE
        if participant.after.active is not expected_active:
            raise ValueError("successful transition has an invalid after activity")
        last = participant.after.last_transition
        if (last.world_uid, last.origin_timeline_id, last.change_uid) != (
            prepared.base.world_uid, prepared.base.active_timeline_id, intent.change_uid
        ):
            raise ValueError("after state must reference this transition and its captured scope")
