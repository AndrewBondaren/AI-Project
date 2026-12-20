"""Engine's structural value vocabulary, independent of checkpoint storage versions."""

from enum import StrEnum, auto
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.dataModel.engine.dag.identity import ContractVersionValue


class ProjectionFormat(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra="forbid", revalidate_instances="always")

    version: ContractVersionValue


class ProjectionKind(StrEnum):
    NONE = auto()
    BOOL = auto()
    INT = auto()
    STR = auto()
    BYTES = auto()
    UUID = auto()
    FLOAT = auto()
    ENUM = auto()
    TUPLE = auto()
    MODEL = auto()


type Projection = (
    tuple[Literal[ProjectionKind.NONE]]
    | tuple[Literal[ProjectionKind.BOOL], bool]
    | tuple[Literal[ProjectionKind.INT], int]
    | tuple[Literal[ProjectionKind.STR, ProjectionKind.BYTES, ProjectionKind.UUID, ProjectionKind.FLOAT], str]
    | tuple[Literal[ProjectionKind.ENUM], str, str, Projection]
    | tuple[Literal[ProjectionKind.TUPLE], int, tuple[Projection, ...]]
    | tuple[Literal[ProjectionKind.MODEL], str, str, tuple[tuple[str, Projection], ...]]
)
