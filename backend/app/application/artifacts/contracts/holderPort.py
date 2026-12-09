"""Shared live-set and transactional handoff port for staged/published content."""

from contextlib import AbstractAsyncContextManager
from typing import TYPE_CHECKING, Protocol
from app.application.artifacts.storage.artifactCatalog import IArtifactCatalog
from app.application.worldSnapshot.contracts.commitScope import CommitScope
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.holders import ArtifactHolderRef, OperationHolder, SnapshotHolder
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef
if TYPE_CHECKING:
    from app.application.artifacts.staging.artifactStageWriter import IArtifactWriteAdmission


class IArtifactHolders(Protocol):
    def assert_publication_binding(self, catalog: IArtifactCatalog, admission: "IArtifactWriteAdmission") -> None: ...
    def protect_for_publication(self, ref: ArtifactRef, lease: OperationLeaseRef) -> AbstractAsyncContextManager[OperationHolder | SnapshotHolder]: ...
    async def acquire(self, ref: ArtifactRef, holder: ArtifactHolderRef) -> None: ...
    async def release(self, ref: ArtifactRef, holder: ArtifactHolderRef) -> None:
        """Operation holds require closed writer admission and drained claims before release."""
        ...
    async def holders(self, ref: ArtifactRef) -> tuple[ArtifactHolderRef, ...]: ...
    async def is_held(self, ref: ArtifactRef, holder: ArtifactHolderRef) -> bool: ...
    async def read_operation_held(self, scope: CommitScope, lease: OperationLeaseRef) -> tuple[ArtifactRef, ...]:
        """Read exact-fence holds of a staged CLOSED/APPLYING attempt in its write scope.

        Invalid attempt/storage raises PublicationInfrastructureError; malformed
        lease raises ValidationError. Unknown/cancellation propagate unchanged.
        This observation neither drains writers nor authorizes transfer.
        """
        ...
    async def handoff(self, scope: CommitScope, lease: OperationLeaseRef,
                      snapshots: tuple[SnapshotRef, ...], retained_refs: tuple[ArtifactRef, ...]) -> None:
        """Acquire published holds and release only transferred operation refs atomically."""
        ...
