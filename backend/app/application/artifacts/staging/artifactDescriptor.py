"""Canonical descriptor preparation for one fixed content format."""

from pydantic import BaseModel, TypeAdapter

from app.application.artifacts.contracts.formatBackend import ArtifactFormatContract
from app.application.artifacts.errors import ArtifactCodecError
from app.application.artifacts.staging.stageErrors import ArtifactInputRejected
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.staging.preparedArtifact import PreparedArtifact, PreparedArtifactBase
from app.dataModel.artifacts.staging.stageInput import ArtifactStageInputBase
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInputBase
from app.dataModel.artifacts.staging.stageAttempt import ArtifactStageInputFailure
from app.application.artifacts.staging.stageAttemptErrors import ArtifactStageInputRejected
from app.dataModel.artifacts.staging.inputErrors import ArtifactInputError, ArtifactInputIssue, ArtifactInputIssueCode
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.fields.fieldRef import FieldRef
from app.dataModel.patch.values import FormatVersion
from app.encoding.canonicalCodec import content_digest


class ArtifactDescriptorBuilder[C: bytes | BaseModel]:
    def __init__(self, contract: ArtifactFormatContract[C], version: FormatVersion,
                 registry: ArtifactFormatRegistryBinding) -> None:
        registry.resolve(contract)
        version = TypeAdapter(FormatVersion).validate_python(version, strict=True)
        if version not in contract.supported_versions:
            raise ValueError("unsupported artifact version")
        self._contract, self._version, self._registry = contract, version, registry

    def build(self, content: C) -> ArtifactRef:
        try:
            data = self._registry.encode(self._contract, content)
            rows = None if self._contract.row_count is None else self._contract.row_count(content)
            if rows is not None and (type(rows) is not int or rows < 0):
                raise ValueError("invalid artifact row count")
        except Exception as error:
            raise ArtifactCodecError("artifact codec failed") from error
        return ArtifactRef(kind=self._contract.kind, format_key=self._contract.key,
            format_version=self._version, content_hash=content_digest(data).hex(),
            nbytes=len(data), row_count=rows)

    def prepare(self, content: C) -> PreparedArtifact[C]:
        return PreparedArtifact[self._contract.content_model](content=content, descriptor=self.build(content))

    def check(self, prepared: PreparedArtifact[C]) -> None:
        descriptor: FieldRef[PreparedArtifactBase, ArtifactRef] = FieldRef(
            lambda: PreparedArtifactBase, lambda value: value.descriptor)
        if self.build(prepared.content) != descriptor.select(prepared):
            path = (CheckedPath.root(ArtifactStageInputBase)
                .field(FieldRef(lambda: ArtifactStageInputBase, lambda value: value.prepared))
                .field(descriptor).freeze())
            raise ArtifactInputRejected(ArtifactInputError(issues=(ArtifactInputIssue(
                code=ArtifactInputIssueCode.DESCRIPTOR_MISMATCH, path=path,
                message="prepared artifact descriptor differs from content"),)))

    def check_authorized(self, prepared: PreparedArtifact[C]) -> None:
        descriptor: FieldRef[PreparedArtifactBase, ArtifactRef] = FieldRef(
            lambda: PreparedArtifactBase, lambda value: value.descriptor)
        if self.build(prepared.content) != descriptor.select(prepared):
            path = (CheckedPath.root(ArtifactAuthorizedStageInputBase)
                .field(FieldRef(lambda: ArtifactAuthorizedStageInputBase, lambda value: value.prepared))
                .field(descriptor).freeze())
            raise ArtifactStageInputRejected(ArtifactStageInputFailure(
                fields=ArtifactInputError(issues=(ArtifactInputIssue(
                    code=ArtifactInputIssueCode.DESCRIPTOR_MISMATCH, path=path,
                    message="prepared artifact descriptor differs from content"),)), binding=None))
