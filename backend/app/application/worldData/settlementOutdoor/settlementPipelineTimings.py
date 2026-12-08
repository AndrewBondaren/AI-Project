"""Wall timings for outdoor settlement packing and topology.

Serial stages: named parts sum to ≤ ``c11_s`` / ``topology_s``. Remainder is
skip-checks and cheap glue. Do **not** name generate time ``materialize_s``
(that key is FineTerrain column fill in ``GradePipelineTimings``).

SoT keys: ``docs/tz_application_performance.md``, ``docs/tz_settlement_outdoor.md``.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, fields, replace
from typing import TypedDict

from app.application.worldData.generators.assemblers.settlementAssembler.timings import (
    SettlementAssembleTimings,
)


def _r(value: float) -> float:
    return round(float(value), 3)


class SettlementPackingLogFields(TypedDict):
    setup_s: float
    terrain_s: float
    catalog_s: float
    topology_s: float
    generate_s: float
    assemble_cache_s: float
    assemble_packing_s: float
    assemble_area_s: float
    assemble_streets_s: float
    assemble_barriers_s: float
    assemble_occupancy_s: float
    extract_s: float
    encode_s: float
    sql_s: float
    publish_s: float
    c11_s: float


class TopologyLogFields(TypedDict):
    setup_s: float
    topo_terrain_s: float
    topo_slots_s: float
    topo_streets_s: float
    topo_extract_s: float
    topo_sql_s: float
    topology_s: float


class WallClock:
    """Lap timer: ``lap()`` is seconds since the previous lap or start."""

    __slots__ = ("_origin", "_mark")

    def __init__(self) -> None:
        now = time.perf_counter()
        self._origin = now
        self._mark = now

    def lap(self) -> float:
        now = time.perf_counter()
        dt = now - self._mark
        self._mark = now
        return dt

    def total(self) -> float:
        return time.perf_counter() - self._origin


_PACKING_SUFFIX_KEYS = (
    "setup_s",
    "terrain_s",
    "catalog_s",
    "topology_s",
    "generate_s",
    "assemble_cache_s",
    "assemble_packing_s",
    "assemble_area_s",
    "assemble_streets_s",
    "assemble_barriers_s",
    "assemble_occupancy_s",
    "extract_s",
    "encode_s",
    "sql_s",
    "publish_s",
    "c11_s",
)

_TOPOLOGY_SUFFIX_KEYS = (
    "setup_s",
    "topo_terrain_s",
    "topo_slots_s",
    "topo_streets_s",
    "topo_extract_s",
    "topo_sql_s",
    "topology_s",
)


@dataclass(frozen=True, slots=True)
class SettlementPipelineTimings:
    setup_s: float = 0.0
    terrain_s: float = 0.0
    catalog_s: float = 0.0
    topology_s: float = 0.0
    generate_s: float = 0.0
    assemble_cache_s: float = 0.0
    assemble_packing_s: float = 0.0
    assemble_area_s: float = 0.0
    assemble_streets_s: float = 0.0
    assemble_barriers_s: float = 0.0
    assemble_occupancy_s: float = 0.0
    extract_s: float = 0.0
    encode_s: float = 0.0
    sql_s: float = 0.0
    publish_s: float = 0.0
    c11_s: float = 0.0
    topo_terrain_s: float = 0.0
    topo_slots_s: float = 0.0
    topo_streets_s: float = 0.0
    topo_extract_s: float = 0.0
    topo_sql_s: float = 0.0

    @classmethod
    def from_parts(
        cls,
        *,
        assemble: SettlementAssembleTimings | None = None,
        topology: SettlementPipelineTimings | None = None,
        **values: float,
    ) -> SettlementPipelineTimings:
        payload: dict[str, float] = dict(values)
        if assemble is not None:
            payload.setdefault("assemble_cache_s", assemble.cache_s)
            payload.setdefault("assemble_packing_s", assemble.packing_s)
            payload.setdefault("assemble_area_s", assemble.area_s)
            payload.setdefault("assemble_streets_s", assemble.streets_s)
            payload.setdefault("assemble_barriers_s", assemble.barriers_s)
            payload.setdefault("assemble_occupancy_s", assemble.occupancy_s)
        if topology is not None:
            payload.setdefault("topo_terrain_s", topology.topo_terrain_s)
            payload.setdefault("topo_slots_s", topology.topo_slots_s)
            payload.setdefault("topo_streets_s", topology.topo_streets_s)
            payload.setdefault("topo_extract_s", topology.topo_extract_s)
            payload.setdefault("topo_sql_s", topology.topo_sql_s)
        known = {item.name for item in fields(cls)}
        return cls(**{key: value for key, value in payload.items() if key in known})

    def with_packing_wall(self, packing_s: float) -> SettlementPipelineTimings:
        return replace(self, c11_s=packing_s)

    def as_dict(self) -> dict[str, float]:
        return {item.name: _r(getattr(self, item.name)) for item in fields(self)}

    @classmethod
    def wire_keys(cls) -> tuple[str, ...]:
        return tuple(item.name for item in fields(cls))

    def _suffix(self, keys: tuple[str, ...]) -> str:
        d = self.as_dict()
        return "".join(f" {key}={d[key]:.2f}" for key in keys)

    def packing_log_suffix(self) -> str:
        return self._suffix(_PACKING_SUFFIX_KEYS)

    def topology_log_suffix(self) -> str:
        return self._suffix(_TOPOLOGY_SUFFIX_KEYS)

    def packing_log_fields(self) -> SettlementPackingLogFields:
        return SettlementPackingLogFields(
            setup_s=_r(self.setup_s), terrain_s=_r(self.terrain_s),
            catalog_s=_r(self.catalog_s), topology_s=_r(self.topology_s),
            generate_s=_r(self.generate_s), assemble_cache_s=_r(self.assemble_cache_s),
            assemble_packing_s=_r(self.assemble_packing_s), assemble_area_s=_r(self.assemble_area_s),
            assemble_streets_s=_r(self.assemble_streets_s), assemble_barriers_s=_r(self.assemble_barriers_s),
            assemble_occupancy_s=_r(self.assemble_occupancy_s), extract_s=_r(self.extract_s),
            encode_s=_r(self.encode_s), sql_s=_r(self.sql_s),
            publish_s=_r(self.publish_s), c11_s=_r(self.c11_s))

    def topology_log_fields(self) -> TopologyLogFields:
        return TopologyLogFields(
            setup_s=_r(self.setup_s), topo_terrain_s=_r(self.topo_terrain_s),
            topo_slots_s=_r(self.topo_slots_s), topo_streets_s=_r(self.topo_streets_s),
            topo_extract_s=_r(self.topo_extract_s), topo_sql_s=_r(self.topo_sql_s),
            topology_s=_r(self.topology_s))
