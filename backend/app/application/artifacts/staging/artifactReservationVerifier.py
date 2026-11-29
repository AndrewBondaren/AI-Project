"""Verification inside an already acquired reservation writer context."""

from typing import TYPE_CHECKING
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.artifacts.lifecycle.lease import StagingReservation
if TYPE_CHECKING:
    from app.application.artifacts.staging.artifactStageWriter import IArtifactWriteAdmission


class ArtifactReservationVerifier:
    def __init__(self, registry: ArtifactFormatRegistryBinding, admission: "IArtifactWriteAdmission") -> None:
        self._registry, self._admission = registry, admission

    def assert_binding(self, registry: ArtifactFormatRegistryBinding, admission: "IArtifactWriteAdmission") -> None:
        if registry is not self._registry or admission is not self._admission:
            raise PublicationInfrastructureError("verifier uses another registry/admission")

    async def verify(self, reservation: StagingReservation) -> None:
        await self._admission.assert_writable(reservation.lease)
        await self._registry.verify(reservation.ref)
        await self._admission.assert_writable(reservation.lease)
