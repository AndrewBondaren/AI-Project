"""Joint terminal allocation; preserve the existing Time and Lifecycle manifests."""
from app.composition.snapshotTime.manifest import TIME_SNAPSHOT_SCHEMA
from app.dataModel.encoding.schemaManifest import CanonicalSchemaManifest, CanonicalTypeKind, RegisteredTypeEntry
from app.encoding.canonicalCodec import merge_manifests
from tests.lifecycle.support.snapshotManifest import MOCK_SNAPSHOT_MANIFEST
from tests.lifecycle.support.timeLifecycleContracts import TimeLifecycleSnapshotApplyResult


TIME_LIFECYCLE_MANIFEST = merge_manifests(
    TIME_SNAPSHOT_SCHEMA, MOCK_SNAPSHOT_MANIFEST,
    CanonicalSchemaManifest(entries=(RegisteredTypeEntry(
        type_id=94092, python_type=TimeLifecycleSnapshotApplyResult, kind=CanonicalTypeKind.RECORD),)),
)
