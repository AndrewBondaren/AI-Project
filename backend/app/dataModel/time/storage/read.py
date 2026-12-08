"""Required clock read at an exact Snapshot-resolved source address."""

from app.dataModel.time.values.point import TimeRecord
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceBinding


class TimeAcceptedStateRead(TimeRecord):
    publication: WorldPublicationRef
    source: SectionSourceBinding
