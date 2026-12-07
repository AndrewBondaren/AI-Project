"""Exact SQLite source addresses and one attempt's metadata reuse."""
import unittest
import asyncio
from copy import deepcopy
from unittest.mock import patch
from app.application.publication.errors import PublicationInfrastructureError
from app.application.worldSnapshot.errors import SnapshotSourceResolutionError
from app.application.worldSnapshot.service.attemptMetadataReader import SnapshotAttemptMetadataReader
from app.application.worldSnapshot.service.sectionSourceResolver import SnapshotSectionSourceResolver
from app.dataModel.worldSnapshot.diagnostics.sectionSource import SnapshotSourceFaultCode as Code
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceRequest, SnapshotSectionSource, InitialSectionSource
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from app.dataModel.worldSnapshot.sections.refs import SectionStateRef
from tests.snapshotCore.storage.publication.test_accepted_state_reader import publish
from tests.snapshotCore.storage.publication.test_history import KEY, OTHER, receipt
from tests.snapshotCore.support.fixtures import live_database, live_started, run_async
from app.application.worldSnapshot.service.publishedDependencyResolver import SnapshotPublishedDependencyResolver
from app.application.worldSnapshot.service.snapshotAttemptErrors import _SnapshotValidationRefused
from app.dataModel.patch.sections.dependency import PublishedSectionDependency
from app.dataModel.patch.sections.section import DomainSection, SectionHeader
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from tests.snapshotCore.support.fakeSection import HeaderOnlyPatch


class SectionSourceTests(unittest.TestCase):
    def test_published_dependency_inherited_membership_and_negative_owner(self):
        async def check():
            async with live_database() as bundle:
                initial = await live_started(bundle)
                parent = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="parent")
                state = SectionStateRef(snapshot=parent, section_key=KEY, format_version=1)
                first = await publish(bundle, initial, "op", parent, state, (receipt(states=(state,)),))
                child = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="child")
                latest = await publish(bundle, first, "op2", child, state, (receipt(key=OTHER),))
                for ref, valid in ((state, True), (SectionStateRef(snapshot=child, section_key=KEY, format_version=1), False)):
                    dep = PublishedSectionDependency(section_ref=ref)
                    section = DomainSection[HeaderOnlyPatch](header=SectionHeader(key=OTHER, format_version=1, depends_on=(dep,)),
                        patches=(HeaderOnlyPatch(header=PatchHeader(ref=PatchRef(operation_id="candidate", section_key=OTHER, ordinal=0),
                            format_version=1, depends_on=(), artifacts=())),))
                    request = PatchSet[DomainSection[HeaderOnlyPatch]](format_version=1, operation_id="candidate",
                        preparation_fingerprint="a"*64, world_uid="w1", timeline_id="t1", turn_id=3,
                        expected_world=latest, expected_players=(), sections=(section,))
                    async with bundle[1].transaction("candidate") as scope:
                        reader = SnapshotAttemptMetadataReader(bundle[4], scope.read_scope)
                        resolver = SnapshotPublishedDependencyResolver(reader)
                        if valid:
                            with patch.object(bundle[4], "read", wraps=bundle[4].read) as read:
                                self.assertEqual(await resolver.resolve(request), (dep,))
                                await reader.read(child)
                                self.assertEqual(read.await_count, 1)
                        else:
                            with self.assertRaises(_SnapshotValidationRefused):
                                await resolver.resolve(request)
        run_async(check())

    def test_corrupt_identity_scope_and_cancellation(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, _, history, _ = bundle
                initial = await live_started(bundle)
                snapshot = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="parent")
                state = SectionStateRef(snapshot=snapshot, section_key=KEY, format_version=1)
                current = await publish(bundle, initial, "op", snapshot, state, (receipt(states=(state,)),))
                original = await history.read(snapshot)
                async with commits.transaction("source") as scope:
                    for attribute, value, code in (
                            ("turn_id", "corrupt", Code.METADATA_CORRUPT),
                            ("states", original.states + original.states, Code.METADATA_CORRUPT),
                            ("ref", WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="wrong"),
                             Code.METADATA_IDENTITY_MISMATCH)):
                        invalid = deepcopy(original)
                        object.__setattr__(invalid, attribute, value)
                        with patch.object(history, "read", return_value=invalid):
                            resolver = SnapshotSectionSourceResolver(world, SnapshotAttemptMetadataReader(history, scope.read_scope))
                            with self.assertRaises(SnapshotSourceResolutionError) as caught:
                                await resolver.resolve(SectionSourceRequest(publication=current, section_key=KEY), scope=scope.read_scope)
                            self.assertIs(caught.exception.fault.code, code)
                            self.assertIsNotNone(caught.exception.__cause__)
                    cancelled = asyncio.CancelledError()
                    with patch.object(history, "read", side_effect=cancelled):
                        resolver = SnapshotSectionSourceResolver(world, SnapshotAttemptMetadataReader(history, scope.read_scope))
                        with self.assertRaises(asyncio.CancelledError) as caught:
                            await resolver.resolve(SectionSourceRequest(publication=current, section_key=KEY), scope=scope.read_scope)
                        self.assertIs(caught.exception, cancelled)
                    saved = SnapshotAttemptMetadataReader(history, scope.read_scope)
                async with commits.transaction("other") as other:
                    with self.assertRaises(PublicationInfrastructureError):
                        saved.assert_scope(other.read_scope)
        run_async(check())

    def test_headless_then_inherited_state_and_closed_cache(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, _, history, _ = bundle
                initial = await live_started(bundle)
                async with commits.transaction("headless") as scope:
                    metadata = SnapshotAttemptMetadataReader(history, scope.read_scope)
                    resolver = SnapshotSectionSourceResolver(world, metadata)
                    source = await resolver.resolve(SectionSourceRequest(publication=initial, section_key=KEY), scope=scope.read_scope)
                    self.assertEqual(source, InitialSectionSource(query_publication=initial, source_publication=initial, section_key=KEY))
                    self.assertEqual(dict(metadata.bases), {})
                parent = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="parent")
                state = SectionStateRef(snapshot=parent, section_key=KEY, format_version=1)
                first = await publish(bundle, initial, "op", parent, state, (receipt(states=(state,)),))
                child = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="child")
                latest = await publish(bundle, first, "op2", child, state, (receipt(key=OTHER),))
                with patch.object(history, "read", wraps=history.read) as read:
                    async with commits.transaction("source") as scope:
                        metadata = SnapshotAttemptMetadataReader(history, scope.read_scope)
                        # Expected-context parent read seeds this same attempt reader.
                        parent_metadata = await metadata.read(child)
                        resolver = SnapshotSectionSourceResolver(world, metadata)
                        source = await resolver.resolve(SectionSourceRequest(publication=latest, section_key=KEY), scope=scope.read_scope)
                        self.assertEqual(source, SnapshotSectionSource(query_publication=latest, state_ref=state))
                        self.assertIs(await metadata.read(child), parent_metadata)
                        self.assertEqual(read.await_count, 1)
                    with self.assertRaises(PublicationInfrastructureError):
                        await metadata.read(child)
        run_async(check())

    def test_missing_sources_and_mismatch_are_typed_without_fallback(self):
        async def check():
            async with live_database() as bundle:
                _, commits, world, _, history, _ = bundle
                initial = await live_started(bundle)
                snapshot = WorldSnapshotRef(world_uid="w1", timeline_id="t1", snapshot_id="parent")
                state = SectionStateRef(snapshot=snapshot, section_key=KEY, format_version=1)
                current = await publish(bundle, initial, "op", snapshot, state, (receipt(states=(state,)),))
                async with commits.transaction("source") as scope:
                    for key, expected in ((OTHER, Code.SECTION_MISSING),):
                        resolver = SnapshotSectionSourceResolver(world, SnapshotAttemptMetadataReader(history, scope.read_scope))
                        with self.assertRaises(SnapshotSourceResolutionError) as caught:
                            await resolver.resolve(SectionSourceRequest(publication=current, section_key=key), scope=scope.read_scope)
                        self.assertIs(caught.exception.fault.code, expected)
                    for observed, code in ((None, Code.PUBLICATION_MISSING), (initial, Code.PUBLICATION_MISMATCH)):
                        with patch.object(world, "read_exact", return_value=observed), patch.object(history, "read", wraps=history.read) as read:
                            resolver = SnapshotSectionSourceResolver(world, SnapshotAttemptMetadataReader(history, scope.read_scope))
                            with self.assertRaises(SnapshotSourceResolutionError) as caught:
                                await resolver.resolve(SectionSourceRequest(publication=current, section_key=KEY), scope=scope.read_scope)
                            self.assertIs(caught.exception.fault.code, code)
                            read.assert_not_awaited()
                    with patch.object(history, "read", return_value=None):
                        resolver = SnapshotSectionSourceResolver(world, SnapshotAttemptMetadataReader(history, scope.read_scope))
                        with self.assertRaises(SnapshotSourceResolutionError) as caught:
                            await resolver.resolve(SectionSourceRequest(publication=current, section_key=KEY), scope=scope.read_scope)
                        self.assertIs(caught.exception.fault.code, Code.METADATA_MISSING)
        run_async(check())
