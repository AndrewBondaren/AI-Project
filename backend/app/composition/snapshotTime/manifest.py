"""Accepted Time terminal identities, preserving shared and native assignments."""

from app.application.time.encoding.manifest import TIME_SECTION_SCHEMA
from app.composition.snapshotTime.contracts import TimeSnapshotApplyResult
from app.dataModel.encoding.schemaManifest import CanonicalSchemaManifest, CanonicalTypeKind, RegisteredTypeEntry
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection
from app.dataModel.time.results.commit import TimeCommitIssueCode, TimeCommitRelationIssue
from app.encoding.canonicalCodec import merge_manifests

TIME_SNAPSHOT_SCHEMA = merge_manifests(TIME_SECTION_SCHEMA, CanonicalSchemaManifest(entries=(
    RegisteredTypeEntry(type_id=31007, python_type=TimeCommitIssueCode, kind=CanonicalTypeKind.ENUM),
    RegisteredTypeEntry(type_id=31139, python_type=PrepareTimeAdvanceSection, kind=CanonicalTypeKind.RECORD),
    RegisteredTypeEntry(type_id=31140, python_type=TimeCommitRelationIssue, kind=CanonicalTypeKind.RECORD),
    RegisteredTypeEntry(type_id=20150, python_type=TimeSnapshotApplyResult, kind=CanonicalTypeKind.RECORD),
)))
