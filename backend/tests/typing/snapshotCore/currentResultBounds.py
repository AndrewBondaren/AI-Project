"""Both current compositions retain exact result types across all consumers."""
from typing import assert_type
from app.application.artifacts.staging.artifactStaging import ArtifactStagingService
from app.application.artifacts.contracts.stagingPort import IArtifactStaging
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.holders import VerifiedArtifactRef
from app.application.worldSnapshot.service.snapshotArtifactVerifier import SnapshotArtifactVerifier


async def publication_verification[R: SnapshotApplyResult[BaseModel]](
    port: IArtifactStaging[R], verifier: SnapshotArtifactVerifier[R],
    ref: ArtifactRef, lease: OperationLeaseRef,
) -> None:
    assert_type(await port.verify_for_publication(ref, lease), VerifiedArtifactRef)
    assert_type(await verifier.verify(ref, lease), VerifiedArtifactRef)


async def staging_mock(service: ArtifactStagingService[MockSnapshotApplyResult], lease: OperationLeaseRef) -> None:
    port: IArtifactStaging[MockSnapshotApplyResult] = service
    assert_type(await service.finish_preparation(lease, ()), OperationRecord[MockSnapshotApplyResult])
    assert_type(await service.recover(lease.operation_id), OperationRecord[MockSnapshotApplyResult])
    assert_type(await service.cancel(lease.operation_id, lease.fence), OperationRecord[MockSnapshotApplyResult])
    assert_type(await port.finish_preparation(lease, ()), OperationRecord[MockSnapshotApplyResult])
    assert_type(await port.recover(lease.operation_id), OperationRecord[MockSnapshotApplyResult])
    assert_type(await port.cancel(lease.operation_id, lease.fence), OperationRecord[MockSnapshotApplyResult])


async def staging_snapshot(service: ArtifactStagingService[SnapshotTestResult], lease: OperationLeaseRef) -> None:
    port: IArtifactStaging[SnapshotTestResult] = service
    assert_type(await service.finish_preparation(lease, ()), OperationRecord[SnapshotTestResult])
    assert_type(await service.recover(lease.operation_id), OperationRecord[SnapshotTestResult])
    assert_type(await service.cancel(lease.operation_id, lease.fence), OperationRecord[SnapshotTestResult])
    assert_type(await port.finish_preparation(lease, ()), OperationRecord[SnapshotTestResult])
    assert_type(await port.recover(lease.operation_id), OperationRecord[SnapshotTestResult])
    assert_type(await port.cancel(lease.operation_id, lease.fence), OperationRecord[SnapshotTestResult])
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
from app.application.worldSnapshot.service.snapshotPublicationAdmission import SnapshotPublicationAdmission
from app.application.worldSnapshot.service.snapshotSectionApplication import SnapshotSectionApplication
from app.application.worldSnapshot.service.snapshotAttemptErrors import _ApplyRefused, _SnapshotValidationRefused
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt, SectionRefused
from app.dataModel.artifacts.lifecycle.operation.claim import PublicationOwner
from app.dataModel.identity.uid import EntityUid
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyRelationIssue
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope
from collections.abc import Mapping


def inferred_staging_constructors(
    mock: ArtifactStagingService[MockSnapshotApplyResult],
    snapshot: ArtifactStagingService[SnapshotTestResult],
) -> None:
    inferred_mock = ArtifactStagingService(mock._registry, mock._catalog, mock._leases,
        mock._holders, mock._gc, mock._ledger, mock._log, verifier=mock._verifier)
    inferred_snapshot = ArtifactStagingService(snapshot._registry, snapshot._catalog, snapshot._leases,
        snapshot._holders, snapshot._gc, snapshot._ledger, snapshot._log, verifier=snapshot._verifier)
    assert_type(inferred_mock, ArtifactStagingService[MockSnapshotApplyResult])
    assert_type(inferred_snapshot, ArtifactStagingService[SnapshotTestResult])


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


async def extracted_owners[S: DomainSection, D: BaseModel, R: SnapshotApplyResult[BaseModel]](
    service: WorldSnapshotService[S, D, R], admission: SnapshotPublicationAdmission[R],
    application: SnapshotSectionApplication[D], request: PatchSet[S],
    context: SnapshotApplyContext[S], bases: Mapping[SnapshotRef, SnapshotEnvelope],
    operation_id: EntityUid, world_uid: EntityUid, fingerprint: RevisionHex,
    refusal: _ApplyRefused[D], validation: _SnapshotValidationRefused[D],
) -> None:
    assert_type(await service.apply(request), R)
    assert_type(await admission.claim(operation_id, world_uid, fingerprint, fingerprint), PublicationOwner | R)
    assert_type(await application.apply(request.sections[0], 0, context, bases, request), SectionApplyReceipt)
    assert_type(await application._registry.resolve(request.sections[0]).apply(request.sections[0], context),
                SectionApplyReceipt | SectionRefused[D])
    assert_type(refusal.refusal.diagnostics, tuple[D, ...])
    assert_type(validation.diagnostics, tuple[SnapshotApplyRelationIssue | D, ...])

from app.dataModel.artifacts.lifecycle.holderEventKind import ArtifactHolderEventKind
from app.db.models.artifacts.holderRows import ArtifactHolderEventRow
from app.db.repositories.sqlite.artifacts.holderEvents import SqliteArtifactHolderEvents
from app.db.repositories.sqlite.shared.access.scopedAccess import ScopedSqliteAccess
from app.application.worldSnapshot.contracts.commitScope import CommitScope


async def holder_event_types(access: ScopedSqliteAccess, scope: CommitScope) -> None:
    row = ArtifactHolderEventRow("e", "a", "operation", "op", 1, None, None, None, None, 1,
                                 ArtifactHolderEventKind.ACQUIRE)
    assert_type(row.event_kind, ArtifactHolderEventKind)
    await SqliteArtifactHolderEvents.append(access, scope, row, ArtifactHolderEventKind.RELEASE)
