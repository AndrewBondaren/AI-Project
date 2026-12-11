"""A plain model does not satisfy the prepared structural contract."""
from pydantic import BaseModel
from app.dataModel.lifecycle.changes.preparedInvariants import validate_prepared


def missing_structure(value: BaseModel) -> None:
    validate_prepared(value)
