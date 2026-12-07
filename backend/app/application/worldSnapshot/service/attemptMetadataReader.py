"""Validated metadata cache owned by one live transaction read capability."""
from collections.abc import Mapping
from types import MappingProxyType
from pydantic import TypeAdapter, ValidationError
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.storage.historyStore import ISnapshotHistoryStore
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope
from app.dataModel.worldSnapshot.diagnostics.sectionSource import SnapshotSourceFaultCode
from app.encoding.canonicalCodec import CanonicalEncodingError


class SnapshotMetadataReadError(PublicationInfrastructureError):
    def __init__(self, code: SnapshotSourceFaultCode) -> None:
        self.code = code
        super().__init__(code.value)


class SnapshotAttemptMetadataReader:
    def __init__(self, history: ISnapshotHistoryStore, scope: CommitReadScope) -> None:
        scope.assert_active()
        self._history, self._scope = history, scope
        self._cache: dict[SnapshotRef, SnapshotEnvelope] = {}

    def assert_scope(self, scope: CommitReadScope) -> None:
        self._scope.assert_active()
        if scope is not self._scope:
            raise PublicationInfrastructureError("metadata reader belongs to another scope")

    @property
    def bases(self) -> Mapping[SnapshotRef, SnapshotEnvelope]:
        self._scope.assert_active()
        return MappingProxyType(dict(self._cache))

    async def read(self, ref: SnapshotRef) -> SnapshotEnvelope | None:
        self._scope.assert_active()
        ref = TypeAdapter(SnapshotRef).validate_python(ref, strict=True)
        if ref in self._cache:
            return self._cache[ref]
        try:
            metadata = await self._history.read(ref, scope=self._scope)
        except (ValidationError, CanonicalEncodingError) as error:
            raise SnapshotMetadataReadError(SnapshotSourceFaultCode.METADATA_CORRUPT) from error
        self._scope.assert_active()
        if metadata is None:
            return None
        try:
            metadata = TypeAdapter(SnapshotEnvelope).validate_python(metadata, strict=True)
        except ValidationError as error:
            raise SnapshotMetadataReadError(SnapshotSourceFaultCode.METADATA_CORRUPT) from error
        if metadata.ref != ref:
            raise SnapshotMetadataReadError(SnapshotSourceFaultCode.METADATA_IDENTITY_MISMATCH)
        self._cache[ref] = metadata
        return metadata
