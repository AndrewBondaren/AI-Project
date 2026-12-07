"""Source faults carry relation identity rather than fabricated field paths."""
from enum import StrEnum
from typing import Self
from pydantic import BaseModel, ConfigDict, model_validator
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceRequest
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef


class SnapshotSourceFaultCode(StrEnum):
    PUBLICATION_MISSING = "snapshot.source.publication_missing"
    PUBLICATION_MISMATCH = "snapshot.source.publication_mismatch"
    PUBLICATION_NOT_STARTED = "snapshot.source.publication_not_started"
    SOURCE_CONTEXT_INVALID = "snapshot.source.source_context_invalid"
    METADATA_MISSING = "snapshot.source.metadata_missing"
    METADATA_CORRUPT = "snapshot.source.metadata_corrupt"
    METADATA_IDENTITY_MISMATCH = "snapshot.source.metadata_identity_mismatch"
    SECTION_MISSING = "snapshot.source.section_missing"
    SECTION_AMBIGUOUS = "snapshot.source.section_ambiguous"
    STATE_IDENTITY_MISMATCH = "snapshot.source.state_identity_mismatch"


class SnapshotSourceFault(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="always")
    code: SnapshotSourceFaultCode
    request: SectionSourceRequest
    observed_publication: WorldPublicationRef | None

    @model_validator(mode="after")
    def coherent(self) -> Self:
        if self.code is SnapshotSourceFaultCode.PUBLICATION_MISMATCH:
            if self.observed_publication is None or self.observed_publication == self.request.publication:
                raise ValueError("mismatch requires a different observed publication")
        elif self.observed_publication is not None:
            raise ValueError("only mismatch carries an observed publication")
        return self
