"""Exact accepted source addresses; payloads remain domain owned."""
from typing import Self
from pydantic import BaseModel, ConfigDict, model_validator
from app.dataModel.patch.registry.sectionMetadata import SectionKey
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef


class SectionSourceRequest(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="always")
    publication: WorldPublicationRef
    section_key: SectionKey


class SnapshotSectionSource(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="always")
    query_publication: WorldPublicationRef
    state_ref: SectionStateRef

    @model_validator(mode="after")
    def coherent(self) -> Self:
        query, state = self.query_publication, self.state_ref.snapshot
        if (not query.gameplay_started or query.snapshot_head is None
                or query.snapshot_head.timeline_id != query.active_timeline_id
                or not isinstance(state, WorldSnapshotRef) or state.world_uid != query.world_uid
                or state.timeline_id != query.active_timeline_id):
            raise ValueError("source must belong to the active query context")
        return self


class InitialSectionSource(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="always")
    query_publication: WorldPublicationRef
    source_publication: WorldPublicationRef
    section_key: SectionKey

    @model_validator(mode="after")
    def coherent(self) -> Self:
        query = self.query_publication
        if (not query.gameplay_started or self.source_publication != query
                or query.snapshot_head is not None and query.snapshot_head.timeline_id == query.active_timeline_id):
            raise ValueError("initial source requires the exact admitted publication")
        return self


type SectionSourceBinding = SnapshotSectionSource | InitialSectionSource
