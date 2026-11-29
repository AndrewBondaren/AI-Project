"""Internal stage authority ports; execution handles never enter DAG transport."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol
from app.application.artifacts.storage.artifactCatalog import IArtifactCatalog

from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.identity.uid import EntityUid
from app.dataModel.artifacts.lifecycle.lease import StagingReservation
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.staging.stageAttempt import StageAttemptPermit, StageAttemptResult, StageBeginInput, StageRecoveryInput


class StageWriteClaim(Protocol):
    @property
    def permit(self) -> StageAttemptPermit: ...


class IStageExecutionDrain(Protocol):
    async def is_drained(self, scope: CommitReadScope, operation_id: EntityUid) -> bool: ...
    async def assert_drained(self, scope: CommitScope, operation_id: EntityUid) -> None: ...


class IStageAttemptStore(Protocol):
    def assert_write_binding(self, catalog: IArtifactCatalog, admission: object) -> None: ...
    async def begin(self, request: StageBeginInput) -> StageAttemptResult: ...
    async def recover(self, request: StageRecoveryInput) -> StageAttemptResult: ...
    def claim_stage(self, permit: StageAttemptPermit) -> AbstractAsyncContextManager[StageWriteClaim]: ...
    async def seal_stage(self, claim: StageWriteClaim, reservation: StagingReservation) -> ArtifactRef: ...
