"""Public in-memory preparation and standalone staging entries."""

from pydantic import BaseModel

from app.application.artifacts.staging.artifactDescriptor import ArtifactDescriptorBuilder
from app.application.artifacts.staging.artifactInputAdmission import ArtifactInputAdmission
from app.application.artifacts.staging.artifactStageWriter import ArtifactStageWriter
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.artifacts.staging.preparedArtifact import ArtifactPrepareStageInput, PreparedArtifact
from app.dataModel.artifacts.staging.stageInput import ArtifactAuthorizedStageInput


class ArtifactPrepareStageOpenPipeline[C: bytes | BaseModel]:
    def __init__(self, admission: ArtifactInputAdmission[C], descriptors: ArtifactDescriptorBuilder[C]) -> None:
        self._admission, self._descriptors = admission, descriptors

    def prepare_stage(self, request: ArtifactPrepareStageInput[C]) -> PreparedArtifact[C]:
        request = self._admission.prepare(request)
        return self._descriptors.prepare(request.content)


class ArtifactStageOpenPipeline[C: bytes | BaseModel]:
    def __init__(self, admission: ArtifactInputAdmission[C], descriptors: ArtifactDescriptorBuilder[C],
                 writer: ArtifactStageWriter[C]) -> None:
        self._admission, self._descriptors, self._writer = admission, descriptors, writer

    async def stage(self, request: ArtifactAuthorizedStageInput[C]) -> ArtifactRef:
        request = self._admission.authorized_stage(request)
        self._descriptors.check_authorized(request.prepared)
        return await self._writer.write(request.permit, request.prepared)
