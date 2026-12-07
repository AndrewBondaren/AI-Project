"""Required source coverage is enforced before typed participant dispatch."""
import unittest
from unittest.mock import create_autospec
from app.application.patch.contracts.sectionHandler import SectionContract
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.service.attemptContextBuilder import SnapshotAttemptContextBuilder
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.patch.sections.section import SectionHeader
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.reads.sectionSource import InitialSectionSource
from app.dataModel.patch.registry.sectionMetadata import PatchSectionRegistry
from app.dataModel.registryKey import RegistryKey
from tests.snapshotCore.support.fakeSection import (
    FakePatchSet, FakeSection, FakePatch, FakePrepared, FakeChange, FakeTarget,
    FakeSectionHandler, FakeSectionCodec, FakeSectionRefused, FAKE_SECTION_SCHEMA,
)


class SourceContextTests(unittest.TestCase):
    def test_exact_coverage_preserves_binding_and_rejects_missing_duplicate_extra(self):
        contract = SectionContract(key=RegistryKey[PatchSectionRegistry]("test.source"), section_model=FakeSection,
            supported_versions=frozenset({1}), manifest=FAKE_SECTION_SCHEMA)
        registry = SectionRegistry(FakeSectionRefused)
        registry.register(contract, FakeSectionHandler(contract), FakeSectionCodec(contract))
        builder = SnapshotAttemptContextBuilder(registry=registry, source_required_keys=(contract.key,))
        query = WorldPublicationRef(world_uid="world", publication_id="publication", pack_hash="a"*64,
            snapshot_head=None, active_timeline_id="timeline", gameplay_started=True)
        section = FakeSection(header=SectionHeader(key=contract.key, format_version=1, depends_on=()),
            patches=(FakePatch(header=PatchHeader(ref=PatchRef(operation_id="op", section_key=contract.key, ordinal=0),
                format_version=1, depends_on=(), artifacts=()), target=FakeTarget(name="target"),
                change=FakeChange(amount=1), prepared=FakePrepared(values=())),))
        request = FakePatchSet(format_version=1, operation_id="op", preparation_fingerprint="b"*64,
            world_uid="world", timeline_id="timeline", turn_id=1, expected_world=query,
            expected_players=(), sections=(section,))
        source = InitialSectionSource(query_publication=query, source_publication=query, section_key=contract.key)
        scope = create_autospec(CommitReadScope, instance=True)
        for sources in ((), (source, source), (InitialSectionSource(
                query_publication=query, source_publication=query, section_key=RegistryKey[PatchSectionRegistry]("other")),)):
            with self.subTest(sources=sources), self.assertRaises(PublicationInfrastructureError):
                builder.build(request, scope=scope, resolved_dependencies=(), section_sources=sources)
        context = builder.build(request, scope=scope, resolved_dependencies=(), section_sources=(source,))
        self.assertIs(context.section_sources[0], source)
        builder.assert_bound(context, request=request, scope=scope)
        with self.assertRaises(ValueError):
            SnapshotAttemptContextBuilder(registry=registry, source_required_keys=(contract.key, contract.key))
