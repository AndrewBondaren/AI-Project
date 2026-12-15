"""Read World Pack blobs and manifest.

Manifest cache is **validated** against disk stamp ``(mtime_ns, size)`` — after bake
rewrites ``manifest.json``, the next ``.manifest`` access reloads automatically.
"""

from __future__ import annotations

from pathlib import Path

from app.application.worldData.pack.io.packBlobWire import (
    parse_climate_field_payload,
    parse_world_map_tile_payload,
    parse_fine_terrain_chunk_payload,
    parse_settlement_structure_blob,
)
from app.application.worldData.pack.read.fineTerrainDecodeCache import FineTerrainDecodeCache
from app.application.worldData.pack.io.packManifestStore import PackManifestStore
from app.application.worldData.pack.io.tileCodec import (
    PAYLOAD_KIND_CLIMATE,
    PAYLOAD_KIND_WORLD_MAP,
    PAYLOAD_KIND_FINE_TERRAIN,
    TileCodec,
)
from app.application.worldData.pack.io.worldPackPaths import WorldPackPaths
from app.dataModel.worldPack.wire.climateFieldWire import ClimateFieldWire
from app.dataModel.worldPack.wire.fineTerrainChunkWire import FineTerrainChunkWire
from app.dataModel.worldPack.wire.worldMapCellWire import WorldMapCellWire
from app.dataModel.worldPack.meta.worldPackManifest import WorldPackManifest
from app.dataModel.worldPack.wire.settlementStructureWire import SettlementStructureWire
from app.dataModel.worldPack.wire.settlementStructureWire import BuildingShellWire
from app.dataModel.locations.transitions.worldTransitionTypeRegistry import WorldTransitionTypeRegistry
from app.application.worldData.pack.read.settlementStructureIndex import building_with_interior_transitions

# Disk identity of manifest.json — cache hit only if stamp matches.
ManifestStamp = tuple[int, int]  # (mtime_ns, size)


class WorldPackReader:
    def __init__(
        self,
        paths: WorldPackPaths,
        *,
        codec: TileCodec | None = None,
        store: PackManifestStore | None = None,
        fine_terrain_cache: FineTerrainDecodeCache | None = None,
    ) -> None:
        self._paths = paths
        self._codec = codec or TileCodec()
        self._store = store or PackManifestStore()
        self._fine_terrain_cache = fine_terrain_cache
        self._manifest: WorldPackManifest | None = None
        self._manifest_stamp: ManifestStamp | None = None

    # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Replace mtime and size checks with pinned manifest identity.
    def _disk_manifest_stamp(self) -> ManifestStamp | None:
        path = self._paths.manifest_path()
        if not path.is_file():
            return None
        st = path.stat()
        return (int(st.st_mtime_ns), int(st.st_size))

    def _manifest_cache_valid(self) -> bool:
        """Cached manifest is valid iff it was loaded and disk stamp is unchanged."""
        if self._manifest is None or self._manifest_stamp is None:
            return False
        return self._manifest_stamp == self._disk_manifest_stamp()

    def invalidate_manifest(self) -> None:
        """Drop cached manifest (e.g. after in-process bake write)."""
        self._manifest = None
        self._manifest_stamp = None

    def load_manifest(self) -> WorldPackManifest:
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Retire mutable path lookup when readers use pinned manifests.
        path = self._paths.manifest_path()
        if not path.is_file():
            raise FileNotFoundError(f"manifest not found: {path}")
        self._manifest = self._store.load(path)
        self._manifest_stamp = self._disk_manifest_stamp()
        return self._manifest

    @property
    def manifest(self) -> WorldPackManifest:
        if not self._manifest_cache_valid():
            return self.load_manifest()
        assert self._manifest is not None
        return self._manifest

    @property
    def paths(self) -> WorldPackPaths:
        return self._paths

    def has_pack(self) -> bool:
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Check the active V2 publication for Pack presence.
        return self._paths.manifest_path().is_file()

    def read_world_map_tile(self, gx: int, gy: int) -> tuple[int, list[WorldMapCellWire]]:
        path = self._paths.world_map_tile_path(gx, gy)
        kind, payload = self._decode_file(path)
        if kind != PAYLOAD_KIND_WORLD_MAP:
            raise ValueError(f"expected world_map blob at {path}")
        return parse_world_map_tile_payload(payload)

    def read_wilderness_chunk(self, gx: int, gy: int, cx: int, cy: int) -> FineTerrainChunkWire:
        if self._fine_terrain_cache is None:
            return self._load_wilderness_chunk(gx, gy, cx, cy)
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Bind chunk cache hits to the admitted V2 ref.
        return self._fine_terrain_cache.get_wilderness_chunk(
            (gx, gy, cx, cy),
            lambda: self._load_wilderness_chunk(gx, gy, cx, cy),
        )

    def read_location_terrain(self, location_uid: str) -> FineTerrainChunkWire:
        if self._fine_terrain_cache is None:
            return self._load_location_terrain(location_uid)
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Bind location cache hits to the admitted V2 ref.
        return self._fine_terrain_cache.get_location_terrain(
            location_uid,
            lambda: self._load_location_terrain(location_uid),
        )

    def read_settlement_structure(
        self, location_uid: str, *, registry: WorldTransitionTypeRegistry | None = None,
    ) -> SettlementStructureWire:
        # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Parse verified settlement bytes after V2 read cutover.
        path = self._paths.settlement_structure_path(location_uid)
        if not path.is_file():
            raise FileNotFoundError(f"pack blob not found: {path}")
        return parse_settlement_structure_blob(path.read_bytes(), self._codec, registry=registry)

    def read_building_interior_transitions(
        self, settlement_uid: str, building_uid: str, *, registry: WorldTransitionTypeRegistry,
    ) -> BuildingShellWire:
        return building_with_interior_transitions(
            self.read_settlement_structure(settlement_uid, registry=registry), building_uid,
        )

    def read_climate_coarse(self) -> ClimateFieldWire:
        path = self._paths.climate_coarse_path()
        kind, payload = self._decode_file(path)
        if kind != PAYLOAD_KIND_CLIMATE:
            raise ValueError(f"expected climate blob at {path}")
        return parse_climate_field_payload(payload)

    def read_climate_tile(self, gx: int, gy: int) -> ClimateFieldWire:
        path = self._paths.climate_tile_path(gx, gy)
        kind, payload = self._decode_file(path)
        if kind != PAYLOAD_KIND_CLIMATE:
            raise ValueError(f"expected climate blob at {path}")
        return parse_climate_field_payload(payload)

    # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Replace tile and chunk file probes with V2 membership checks.
    def climate_tile_exists(self, gx: int, gy: int) -> bool:
        return self._paths.climate_tile_path(gx, gy).is_file()

    def chunk_exists(self, gx: int, gy: int, cx: int, cy: int) -> bool:
        return self._paths.wilderness_chunk_path(gx, gy, cx, cy).is_file()

    # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Migrate both grade sidecar lookups to verified V2 reads.
    def read_grade_cell_slots_tile(self, gx: int, gy: int):
        from app.application.worldData.pack.io.gradeSlotSidecar import load_grade_slot_sidecar

        return load_grade_slot_sidecar(self._paths.grade_rays_tile_path(gx, gy))

    def read_grade_cell_slots_location(self, location_uid: str):
        from app.application.worldData.pack.io.gradeSlotSidecar import load_grade_slot_sidecar

        return load_grade_slot_sidecar(self._paths.grade_rays_location_path(location_uid))

    def _load_wilderness_chunk(self, gx: int, gy: int, cx: int, cy: int) -> FineTerrainChunkWire:
        path = self._paths.wilderness_chunk_path(gx, gy, cx, cy)
        kind, payload = self._decode_file(path)
        if kind != PAYLOAD_KIND_FINE_TERRAIN:
            raise ValueError(f"expected fine_terrain blob at {path}")
        return parse_fine_terrain_chunk_payload(payload)

    def _load_location_terrain(self, location_uid: str) -> FineTerrainChunkWire:
        path = self._paths.location_terrain_path(location_uid)
        kind, payload = self._decode_file(path)
        if kind != PAYLOAD_KIND_FINE_TERRAIN:
            raise ValueError(f"expected fine_terrain blob at {path}")
        return parse_fine_terrain_chunk_payload(payload)

    # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Decode verified bytes once callers resolve blobs by V2 ref.
    def _decode_file(self, path: Path) -> tuple[int, dict]:
        if not path.is_file():
            raise FileNotFoundError(f"pack blob not found: {path}")
        return self._codec.decode(path.read_bytes())
