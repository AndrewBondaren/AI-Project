"""Closed lifecycle of one artifact holder event chain."""
from enum import StrEnum


class ArtifactHolderEventKind(StrEnum):
    ACQUIRE = "acquire"
    RELEASE = "release"
