from pydantic import BaseModel
from typing import List

from app.application.contracts.intentItem import IntentItem


# LEGACY [чат, вне DAGEngine] ContextSnapContract.actors → схема и проверка ответа context_snap_gatherer.
class ActorSnapshot(BaseModel):
    name: str
    role: str


# LEGACY [чат, вне DAGEngine] ContextSnapGathererNode.contract_json →
# LLMGroupPayloadBuilder.build и ContractValidator.validate.
class ContextSnapContract(BaseModel):
    location: str
    situation: str
    actors: List[ActorSnapshot]
    player_state: str


# LEGACY [чат, вне DAGEngine] IntentDetectionNode.contract_json →
# LLMGroupPayloadBuilder.build и ContractValidator.validate.
class IntentDetectionContract(BaseModel):
    intents: List[IntentItem]
    global_confidence: float | None = None
    reasoning: str | None = None
