"""Violations of the relation between a persisted CALL and its participants."""

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from app.dataModel.engine.dag.identity import InvocationId

if TYPE_CHECKING:
    from app.dataModel.engine.dag.invocations.callBinding import CallMember, CallStep


class CallBindingCode(StrEnum):
    MISSING = "missing"
    EXTRA = "extra"
    CHANGED = "changed"
    DUPLICATE = "duplicate"
    DETACHED = "detached"


@dataclass(frozen=True, slots=True)
class CallBindingIssue:
    code: CallBindingCode
    expected_step: "CallStep | None" = None
    expected: "CallMember | None" = None
    actual_step: "CallStep | None" = None
    actual: "CallMember | None" = None
    detached: InvocationId | None = None
