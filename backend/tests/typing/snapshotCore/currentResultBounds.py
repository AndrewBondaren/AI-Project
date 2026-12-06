"""Both current compositions retain exact result types across all consumers."""
from typing import assert_type
from pydantic import BaseModel
from app.application.worldSnapshot.service.worldSnapshotService import WorldSnapshotService
from app.application.publication.contracts.resultBinding import PublicationResultBinding
from app.application.publication.contracts.operationStore import IOperationStore
from app.application.publication.service.operationLedger import OperationLedger
from app.application.artifacts.storage.artifactLeases import IArtifactLeases
from app.dataModel.artifacts.lifecycle.operation.record import OperationRecord
from app.dataModel.artifacts.lifecycle.operation.claim import OperationClaim, PublicationBusy, PublicationTerminal
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.dataModel.patch.sections.section import DomainSection
from app.db.repositories.sqlite.snapshotCore.operations.terminalCodec import StoredTerminalCodec
from app.db.repositories.sqlite.snapshotCore.operations.publicationEvidence import SqlitePublicationEvidence
from app.db.repositories.sqlite.snapshotCore.operations.operationStore import SqliteOperationStore
from app.db.repositories.sqlite.artifacts.leaseStore import SqliteArtifactLeases
from app.db.repositories.sqlite.artifacts.stageAttemptStore import SqliteStageAttemptStore
from tests.lifecycle.support.snapshotContracts import MockSnapshotApplyResult
from tests.snapshotCore.support.publicationBinding import SnapshotTestResult


type Chain[R: SnapshotApplyResult[BaseModel]] = tuple[
    WorldSnapshotService[DomainSection, BaseModel, R], PublicationResultBinding[R],
    IOperationStore[R], OperationLedger[R], IArtifactLeases[R], OperationRecord[R],
    PublicationTerminal[R], PublicationBusy[R], OperationClaim[R], StoredTerminalCodec[R],
    SqlitePublicationEvidence[R], SqliteOperationStore[R], SqliteArtifactLeases[R],
    SqliteStageAttemptStore[R],
]


def mock_chain(chain: Chain[MockSnapshotApplyResult]) -> None:
    assert_type(chain[1].result_model, type[MockSnapshotApplyResult])
    terminal = chain[5].terminal
    if isinstance(terminal, SnapshotApplyResult):
        assert_type(terminal, MockSnapshotApplyResult)
    claim = chain[8]
    if isinstance(claim, (PublicationTerminal, PublicationBusy)):
        assert_type(claim.record, OperationRecord[MockSnapshotApplyResult])


def snapshot_chain(chain: Chain[SnapshotTestResult]) -> None:
    assert_type(chain[1].result_model, type[SnapshotTestResult])
    terminal = chain[5].terminal
    if isinstance(terminal, SnapshotApplyResult):
        assert_type(terminal, SnapshotTestResult)
    claim = chain[8]
    if isinstance(claim, (PublicationTerminal, PublicationBusy)):
        assert_type(claim.record, OperationRecord[SnapshotTestResult])
