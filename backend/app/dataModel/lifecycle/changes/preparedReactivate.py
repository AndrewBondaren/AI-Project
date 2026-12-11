from typing import Self
from pydantic import BaseModel, ConfigDict, model_validator
from app.dataModel.lifecycle.changes.preparedInvariants import validate_prepared

from app.dataModel.lifecycle.operations.intents import LifecycleReactivate
from app.dataModel.lifecycle.changes.transition import LifecycleTransition
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef


class PreparedLifecycleReactivate[T, R: BaseModel](BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    base: WorldPublicationRef
    transition: LifecycleTransition[T, LifecycleReactivate[T, R]]

    @model_validator(mode="after")
    def coherent_transition(self) -> Self:
        validate_prepared(self)
        return self
