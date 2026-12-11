"""Concrete validator results retain the owning subject and operation."""
from typing import assert_type

from app.dataModel.lifecycle.changes.preparedInvariants import validate_prepared
from pydantic import BaseModel
from app.dataModel.lifecycle.changes.preparedCreate import PreparedLifecycleCreate
from app.dataModel.lifecycle.changes.preparedEnd import PreparedLifecycleEnd
from app.dataModel.lifecycle.changes.preparedReactivate import PreparedLifecycleReactivate
from app.dataModel.lifecycle.changes.preparedReplacement import PreparedLifecycleReplacement


def concrete_results[T, R: BaseModel](create: PreparedLifecycleCreate[T, R], end: PreparedLifecycleEnd[T, R],
                     reactivate: PreparedLifecycleReactivate[T, R], replacement: PreparedLifecycleReplacement[T, R]) -> None:
    assert_type(type(create).model_validate(create), PreparedLifecycleCreate[T, R])
    assert_type(type(end).model_validate(end), PreparedLifecycleEnd[T, R])
    assert_type(type(reactivate).model_validate(reactivate), PreparedLifecycleReactivate[T, R])
    assert_type(type(replacement).model_validate(replacement), PreparedLifecycleReplacement[T, R])
    validate_prepared(create)
    validate_prepared(end)
    validate_prepared(reactivate)
    validate_prepared(replacement)
