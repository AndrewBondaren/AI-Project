"""Pack I/O for ASCII map render — L0 light tiles + location_terrain + wilderness L2."""

from __future__ import annotations

import json
import logging
from collections import Counter
from dataclasses import dataclass

from app.application.worldData.pack.bake.packBakeLog import (
    MISSING_SYSTEM_TERRAIN,
    hydro_hist_is_only_none,
    terrain_hist_is_only_plains,
)
from app.application.worldData.pack.read.packMapHelpers import world_map_cell_span
from app.application.worldData.pack.read.packReadContext import PackReadContext
from app.dataModel.terrain.relief.gradeSlot import GradeCellSlots
from app.dataModel.worldPack.wire.fineTerrainChunkWire import FineTerrainChunkWire
from app.dataModel.worldPack.wire.locationsIndexWire import LocationsIndexWire
from app.dataModel.worldPack.wire.settlementStructureWire import SettlementStructureWire
from app.dataModel.worldPack.wire.territoryVolume import TerritoryVolume
from app.dataModel.worldPack.wire.worldMapCellWire import WorldMapCellWire
from app.db.models.world import World

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PackTileLightView:
    """One macro-tile light grid from ``world_map.zst``."""

    gx: int
    gy: int
    side: int
    cells: dict[tuple[int, int], WorldMapCellWire]


@dataclass(frozen=True)
class PackWorldMapRenderSource:
    """Pack present. ``tiles`` may be empty when L0 blobs are not written yet."""

    tiles: list[PackTileLightView]
    pins: LocationsIndexWire
    tile_macro: int


@dataclass(frozen=True)
class LocationTerrainRenderSource:
    location_uid: str
    volume: TerritoryVolume
    chunk: FineTerrainChunkWire
    slots: tuple[GradeCellSlots, ...] = ()


@dataclass(frozen=True)
class WildernessTileRenderSource:
    """Loaded wilderness L2 chunks for one macro-tile (may be partial)."""

    gx: int
    gy: int
    tile_macro: int
    chunks: list[FineTerrainChunkWire]
    chunks_listed: int
    chunks_loaded: int
    wilderness_refine_status: str | None
    slots: tuple[GradeCellSlots, ...] = ()


def _tile_cell_hists(
    cells: list[WorldMapCellWire],
) -> tuple[dict[str, int], dict[str, int]]:
    terrain = Counter(c.system_terrain or MISSING_SYSTEM_TERRAIN for c in cells)
    hydro = Counter(c.hydrology_role.name for c in cells)
    return dict(terrain), dict(hydro)


class PackRenderReadFacade:
    """Typed pack loads for debug ASCII render — no MapCell adaptation."""

    def __init__(self, context: PackReadContext) -> None:
        self._ctx = context

    def read_locations_index(self, world: World) -> LocationsIndexWire:
        if not self._ctx.has_pack_for(world):
            return LocationsIndexWire()
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Render from the verified V2 index after reader cutover.
        path = self._ctx.reader_for(world).paths.locations_index_path()
        if not path.is_file():
            return LocationsIndexWire()
        raw = json.loads(path.read_text(encoding="utf-8"))
        return LocationsIndexWire.model_validate(raw)

    def try_world_map_source(self, world: World) -> PackWorldMapRenderSource | None:
        """``None`` = no pack on disk; otherwise pins + tiles (possibly empty)."""
        if not self._ctx.has_pack_for(world):
            return None
        reader = self._ctx.reader_for(world)
        tiles: list[PackTileLightView] = []
        all_terrain: Counter[str] = Counter()
        all_hydro: Counter[str] = Counter()
        flat_tiles = 0
        missing_blobs = 0
        for entry in reader.manifest.tiles:
            if not entry.world_map_path:
                continue
            try:
                side, cells = reader.read_world_map_tile(entry.gx, entry.gy)
            except FileNotFoundError:
                missing_blobs += 1
                logger.warning(
                    "pack render read | world=%s missing world_map blob gx=%d gy=%d path=%s",
                    world.world_uid,
                    entry.gx,
                    entry.gy,
                    entry.world_map_path,
                )
                continue
            terrain_hist, hydro_hist = _tile_cell_hists(cells)
            all_terrain.update(terrain_hist)
            all_hydro.update(hydro_hist)
            only_plains = terrain_hist_is_only_plains(terrain_hist)
            only_none = hydro_hist_is_only_none(hydro_hist)
            if cells and only_plains and only_none:
                flat_tiles += 1
            by_xy = {(c.tx, c.ty): c for c in cells}
            tiles.append(
                PackTileLightView(gx=entry.gx, gy=entry.gy, side=side, cells=by_xy),
            )
        pins = self.read_locations_index(world)
        logger.info(
            "pack render world_map source | world=%s tiles=%d pins=%d "
            "flat_tiles=%d missing_blobs=%d terrain=%s hydro=%s",
            world.world_uid,
            len(tiles),
            len(pins.locations),
            flat_tiles,
            missing_blobs,
            dict(all_terrain),
            dict(all_hydro),
        )
        if tiles and flat_tiles == len(tiles):
            logger.warning(
                "pack render world_map all-flat | world=%s tiles=%d — wire is "
                "plains+NONE only (not an ASCII renderer bug)",
                world.world_uid,
                len(tiles),
            )
        return PackWorldMapRenderSource(
            tiles=tiles,
            pins=pins,
            tile_macro=world_map_cell_span(world),
        )

    def has_location_terrain(self, world: World, location_uid: str) -> bool:
        """Manifest ``terrain_path`` and blob file both present."""
        if not self._ctx.has_pack_for(world):
            return False
        reader = self._ctx.reader_for(world)
        entry = reader.manifest.location_entry(location_uid)
        if entry is None or not entry.terrain_path:
            return False
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Check terrain membership in the admitted V2 manifest.
        return reader.paths.location_terrain_path(location_uid).is_file()

    def try_location_terrain(
        self,
        world: World,
        location_uid: str,
    ) -> LocationTerrainRenderSource | None:
        if not self.has_location_terrain(world, location_uid):
            logger.debug(
                "pack render location_terrain missing | world=%s location=%s",
                world.world_uid,
                location_uid,
            )
            return None
        reader = self._ctx.reader_for(world)
        entry = reader.manifest.location_entry(location_uid)
        if entry is None:
            return None
        chunk = reader.read_location_terrain(location_uid)
        logger.info(
            "pack render location_terrain | world=%s location=%s columns=%d "
            "volume=%s",
            world.world_uid,
            location_uid,
            len(chunk.columns),
            entry.territory_volume.model_dump(mode="json"),
        )
        if not chunk.columns:
            logger.warning(
                "pack render location_terrain empty columns | world=%s location=%s",
                world.world_uid,
                location_uid,
            )
        return LocationTerrainRenderSource(
            location_uid=location_uid,
            volume=entry.territory_volume,
            chunk=chunk,
            slots=reader.read_grade_cell_slots_location(location_uid),
        )

    def has_settlement_structure(self, world: World, location_uid: str) -> bool:
        """Manifest ``structure_path`` and blob file both present."""
        if not self._ctx.has_pack_for(world):
            return False
        reader = self._ctx.reader_for(world)
        entry = reader.manifest.settlement_structure_entry(location_uid)
        if entry is None or not entry.structure_path:
            return False
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Check settlement membership in the admitted V2 manifest.
        return reader.paths.settlement_structure_path(location_uid).is_file()

    def try_settlement_structure(
        self,
        world: World,
        location_uid: str,
    ) -> SettlementStructureWire | None:
        if not self.has_settlement_structure(world, location_uid):
            logger.debug(
                "pack render settlement_structure missing | world=%s location=%s",
                world.world_uid,
                location_uid,
            )
            return None
        reader = self._ctx.reader_for(world)
        try:
            wire = reader.read_settlement_structure(location_uid)
        except FileNotFoundError:
            logger.warning(
                "pack render settlement_structure missing blob | world=%s location=%s",
                world.world_uid,
                location_uid,
            )
            return None
        logger.info(
            "pack render settlement_structure | world=%s location=%s districts=%d",
            world.world_uid,
            location_uid,
            len(wire.districts),
        )
        return wire

    def location_uids_with_terrain(self, world: World) -> list[str]:
        if not self._ctx.has_pack_for(world):
            return []
        reader = self._ctx.reader_for(world)
        out: list[str] = []
        for entry in reader.manifest.location_terrain_entries:
            if self.has_location_terrain(world, entry.location_uid):
                out.append(entry.location_uid)
        return sorted(out)

    def try_wilderness_tile(
        self,
        world: World,
        gx: int,
        gy: int,
    ) -> WildernessTileRenderSource | None:
        """``None`` = no pack; otherwise tile source (chunks may be empty)."""
        if not self._ctx.has_pack_for(world):
            return None
        reader = self._ctx.reader_for(world)
        tile = reader.manifest.tile_entry(gx, gy)
        listed = list(tile.chunks) if tile is not None else []
        chunks: list[FineTerrainChunkWire] = []
        for ref in listed:
            if not reader.chunk_exists(gx, gy, ref.cx, ref.cy):
                continue
            chunks.append(reader.read_wilderness_chunk(gx, gy, ref.cx, ref.cy))
        status = None if tile is None else str(tile.wilderness_refine_status)
        logger.info(
            "pack render wilderness tile | world=%s gx=%d gy=%d listed=%d loaded=%d status=%s",
            world.world_uid,
            gx,
            gy,
            len(listed),
            len(chunks),
            status,
        )
        return WildernessTileRenderSource(
            gx=gx,
            gy=gy,
            tile_macro=world_map_cell_span(world),
            chunks=chunks,
            chunks_listed=len(listed),
            chunks_loaded=len(chunks),
            wilderness_refine_status=status,
            slots=reader.read_grade_cell_slots_tile(gx, gy),
        )
