"""Internal Snapshot dependency implemented by the owning storage composition."""
from typing import Protocol
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from app.application.worldSnapshot.service.snapshotAssignedTarget import SnapshotAssignedTarget
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.sections.section import DomainSection


class SnapshotExpectedContext(Protocol):
    async def assign[S: DomainSection](self, request: PatchSet[S], *, scope: CommitReadScope,
                                      metadata_reader: SnapshotAttemptMetadataReader) -> SnapshotAssignedTarget: ...
