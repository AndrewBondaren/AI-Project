"""Resolve source addresses without reading domain payload or opening a scope."""
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.storage.publicationStore import IExactWorldPublicationReader
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader, SnapshotMetadataReadError
from app.application.worldSnapshot.service.acceptedStateReader import AcceptedStateReader
from app.application.worldSnapshot.errors import SnapshotSourceResolutionError
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.worldSnapshot.diagnostics.sectionSource import SnapshotSourceFault, SnapshotSourceFaultCode as Code
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceRequest, SectionSourceBinding, SnapshotSectionSource, InitialSectionSource
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef
from app.dataModel.worldSnapshot.metadata.envelope import WorldSnapshotMetadata
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef


class SnapshotSectionSourceResolver:
    def __init__(self, publications: IExactWorldPublicationReader, metadata: SnapshotAttemptMetadataReader) -> None:
        self._publications, self._metadata = publications, metadata

    async def resolve(self, request: SectionSourceRequest, *, scope: CommitReadScope) -> SectionSourceBinding:
        request = SectionSourceRequest.model_validate(request, strict=True)
        self._metadata.assert_scope(scope)

        def fault(code: Code, observed: WorldPublicationRef | None = None) -> SnapshotSourceResolutionError:
            return SnapshotSourceResolutionError(SnapshotSourceFault(
                code=code, request=request, observed_publication=observed))

        query = request.publication
        observed = await self._publications.read_exact(query.world_uid, query.publication_id, scope=scope)
        self._metadata.assert_scope(scope)
        if observed is None:
            raise fault(Code.PUBLICATION_MISSING)
        if observed != query:
            raise fault(Code.PUBLICATION_MISMATCH, observed)
        if not query.gameplay_started:
            raise fault(Code.PUBLICATION_NOT_STARTED)
        if query.active_timeline_id is None:
            raise fault(Code.SOURCE_CONTEXT_INVALID)
        head = query.snapshot_head
        if head is None or head.timeline_id != query.active_timeline_id:
            return InitialSectionSource(query_publication=query, source_publication=query, section_key=request.section_key)
        try:
            metadata = await self._metadata.read(head)
        except SnapshotMetadataReadError as error:
            raise fault(error.code) from error
        if metadata is None:
            raise fault(Code.METADATA_MISSING)
        if not isinstance(metadata, WorldSnapshotMetadata):
            raise fault(Code.METADATA_IDENTITY_MISMATCH)
        if sum(entry.state.section_key == request.section_key for entry in metadata.states) > 1:
            raise fault(Code.SECTION_AMBIGUOUS)
        try:
            state = AcceptedStateReader.select_state(metadata, request.section_key)
        except PublicationInfrastructureError as error:
            raise fault(Code.STATE_IDENTITY_MISMATCH) from error
        if not isinstance(state, SectionStateRef):
            raise fault(Code.SECTION_MISSING)
        return SnapshotSectionSource(query_publication=query, state_ref=state)
