"""Infrastructure faults of artifact codecs and storage contracts."""

from app.application.publication.errors import PublicationInfrastructureError, UnknownCommitOutcome


class ArtifactCodecError(PublicationInfrastructureError):
    """The fixed codec failed or violated its declared output contract."""


class ArtifactDescriptorConflictError(PublicationInfrastructureError):
    """An existing content identity has a conflicting descriptor."""


class ArtifactStorageInvariantError(PublicationInfrastructureError):
    """Persisted state or a storage result violates an internal contract."""


class ArtifactLiveDrainError(PublicationInfrastructureError):
    """Live execution cleanup was not confirmed; retain its full claim."""


class ArtifactLiveDrainUnknown(UnknownCommitOutcome):
    """Live acquisition or cleanup has an unknown transaction outcome."""
