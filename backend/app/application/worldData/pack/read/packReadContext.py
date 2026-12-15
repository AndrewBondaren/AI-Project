"""Shared pack reader cache and presence — REVIEW-5."""

from __future__ import annotations

from pathlib import Path

from app.dataModel.worldPack.bake.packReadPolicy import PackReadPolicy
from app.application.worldData.pack.read.fineTerrainDecodeCache import FineTerrainDecodeCache
from app.application.worldData.pack.io.packPresence import has_pack as resolve_has_pack
from app.application.worldData.pack.io.worldPackPaths import WorldPackPaths
from app.application.worldData.pack.io.worldPackReader import WorldPackReader
from app.dataModel.worldPack.wire.climateFieldWire import ClimateFieldWire
from app.db.models.world import World


class PackReadContext:
    """Per-world_uid pack paths, reader cache, coarse climate decode."""

    def __init__(
        self,
        world_uid: str,
        *,
        db_path: str,
        read_policy: PackReadPolicy | None = None,
    ) -> None:
        self.world_uid = world_uid
        self._db_path = db_path
        self._default_paths = WorldPackPaths.from_db_parent(db_path, world_uid)
        self._readers: dict[str, WorldPackReader] = {}
        self._climate_cache: dict[str, ClimateFieldWire | None] = {}
        self._climate_tile_cache: dict[tuple[str, int, int], ClimateFieldWire | None] = {}
        self._fine_terrain_cache = FineTerrainDecodeCache(read_policy)

    def paths_for(self, world: World) -> WorldPackPaths:
        return WorldPackPaths.for_world(world, self._db_path)

    # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Retire the root-keyed reader cache when callers pin a publication.
    def reader_for(self, world: World) -> WorldPackReader:
        paths = self.paths_for(world)
        key = str(paths.root)
        reader = self._readers.get(key)
        if reader is None:
            reader = WorldPackReader(paths, fine_terrain_cache=self._fine_terrain_cache)
            self._readers[key] = reader
        return reader

    @property
    def fine_terrain_decode_cache(self) -> FineTerrainDecodeCache:
        return self._fine_terrain_cache

    def has_pack(self) -> bool:
        return resolve_has_pack(None, self._default_paths, db_path=self._db_path)

    def has_pack_for(self, world: World) -> bool:
        return resolve_has_pack(world, self._default_paths, db_path=self._db_path)

    # LEGACY REMOVE(SP-P-V1-REMOVE/V1-06) Bind coarse and tile cache entries to their V2 climate refs.
    def climate_field(self, world: World) -> ClimateFieldWire | None:
        key = str(self.paths_for(world).root)
        if key not in self._climate_cache:
            try:
                self._climate_cache[key] = self.reader_for(world).read_climate_coarse()
            except FileNotFoundError:
                self._climate_cache[key] = None
        return self._climate_cache[key]

    def climate_tile_field(self, world: World, gx: int, gy: int) -> ClimateFieldWire | None:
        root = str(self.paths_for(world).root)
        key = (root, gx, gy)
        if key not in self._climate_tile_cache:
            reader = self.reader_for(world)
            if not reader.climate_tile_exists(gx, gy):
                self._climate_tile_cache[key] = None
            else:
                try:
                    self._climate_tile_cache[key] = reader.read_climate_tile(gx, gy)
                except (FileNotFoundError, ValueError):
                    self._climate_tile_cache[key] = None
        return self._climate_tile_cache[key]

    def invalidate_climate(self, world: World) -> None:
        key = str(self.paths_for(world).root)
        self._climate_cache.pop(key, None)
        stale = [k for k in self._climate_tile_cache if k[0] == key]
        for k in stale:
            del self._climate_tile_cache[k]

    def invalidate_climate_tile(self, world: World, gx: int, gy: int) -> None:
        key = (str(self.paths_for(world).root), gx, gy)
        self._climate_tile_cache.pop(key, None)

    def invalidate_pack(self, world: World) -> None:
        """After bake/write: drop manifest + climate caches for this pack root.

        Manifest also self-validates via disk stamp on read; this covers same-stamp
        races and clears climate that may have been rewritten with the pack.
        """
        self.invalidate_pack_root(self.paths_for(world).root)

    def invalidate_pack_root(self, root: Path) -> None:
        """Invalidate an actual root, including one no longer referenced by world SQL."""
        key = str(root.resolve())
        reader = self._readers.get(key)
        if reader is not None:
            reader.invalidate_manifest()
        self._climate_cache.pop(key, None)
        for stale in [entry for entry in self._climate_tile_cache if entry[0] == key]:
            del self._climate_tile_cache[stale]
