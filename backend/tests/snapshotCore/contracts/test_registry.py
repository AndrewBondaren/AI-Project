"""Explicit registration, exact dispatch and runtime capability declarations (4B1)."""

import ast
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from unittest.mock import create_autospec

from pydantic import BaseModel, Field, ValidationError
from hashlib import sha256
from app.encoding.canonicalCodec import encode as canonical_encode

from app.application.patch.contracts.sectionHandler import SectionContract
from app.application.patch.encoding.sectionFingerprint import SectionFingerprint
from app.application.patch.registry.sectionRegistry import SectionRegistry
from tests.snapshotCore.support.fakeSection import FakeSectionRefused
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.application.worldSnapshot.contracts.context import SnapshotValidationContext, SnapshotApplyContext
from app.application.worldSnapshot.contracts.admittedSectionView import AdmittedSectionView
from app.application.artifacts.contracts.formatBackend import ArtifactBackend, ArtifactFormatContract
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.verificationErrors import ArtifactContentUnavailable
from app.dataModel.artifacts.references import ArtifactFormatRegistry, ArtifactKind, ArtifactRef
from app.dataModel.artifacts.verification import ArtifactVerificationCode
from app.dataModel.encoding.schemaManifest import CanonicalSchemaManifest, CanonicalTypeKind, RegisteredTypeEntry
from app.dataModel.patch.changes.header import PatchHeader, PatchRef
from app.dataModel.patch.registry.sectionMetadata import PatchSectionRegistry
from app.dataModel.patch.sections.section import DomainSection, SectionHeader
from app.dataModel.registryKey import RegistryKey
from app.dataModel.worldSnapshot.identity.publication import WorldPublicationRef
from app.dataModel.worldSnapshot.identity.refs import WorldSnapshotRef
from tests.snapshotCore.support.fakeSection import (
    FakeTarget, FakeChange, FakePrepared, FakePatch, FakeSection, FakeSectionHandler, FakeSectionCodec, FAKE_SECTION_SCHEMA,
)


class SectionRegistryTests(unittest.TestCase):
    def test_section_contract_preserves_inherited_minimum_and_requiredness(self):
        class MissingMinimum(FakeSection):
            patches: tuple[FakePatch, ...]

        class ZeroMinimum(FakeSection):
            patches: tuple[FakePatch, ...] = Field(min_length=0)

        class DefaultPatches(FakeSection):
            patches: tuple[FakePatch, ...] = Field(default=(), min_length=1)

        class StrongerMinimum(FakeSection):
            patches: tuple[FakePatch, ...] = Field(min_length=2)

        for model in (MissingMinimum, ZeroMinimum, DefaultPatches, StrongerMinimum):
            manifest = CanonicalSchemaManifest(entries=(RegisteredTypeEntry(
                type_id=99981, python_type=model, kind=CanonicalTypeKind.RECORD),))
            with self.subTest(model=model):
                if model is StrongerMinimum:
                    replace(self.contract, section_model=model, manifest=manifest)
                else:
                    with self.assertRaisesRegex(TypeError, "field constraints"):
                        replace(self.contract, section_model=model, manifest=manifest)
                    # Registry also revalidates a contract arriving through an unchecked boundary.
                    unchecked = replace(self.contract)
                    object.__setattr__(unchecked, "section_model", model)
                    registry = SectionRegistry(FakeSectionRefused)
                    with self.assertRaisesRegex(TypeError, "field constraints"):
                        registry.register(unchecked, FakeSectionHandler(unchecked), FakeSectionCodec(unchecked))
                    with self.assertRaises(ValueError):
                        registry.require(self.key)

    def test_section_fingerprint_uses_full_checked_bytes_without_behavior(self):
        registry = SectionRegistry(FakeSectionRefused)
        registry.register(self.contract, self.handler, self.section_codec)
        fingerprint = SectionFingerprint(registry)
        original = fingerprint.fingerprint(self.section)
        self.assertEqual(original, sha256(canonical_encode(self.section, self.manifest)).hexdigest())
        patch = self.section.patches[0]
        changed = self.section.model_copy(update={"patches": (patch.model_copy(update={
            "prepared": FakePrepared(values=(3, 2, 1))}),)})
        self.assertEqual(changed.patches[0].header.ref, patch.header.ref)
        self.assertNotEqual(original, fingerprint.fingerprint(changed))
        self.assertEqual(original, fingerprint.fingerprint(self.section))
        for section in (
            self.section.model_copy(update={"header": self.section.header.model_copy(update={"format_version": 3})}),
            self.section.model_copy(update={"header": self.section.header.model_copy(update={"key": "unknown"})}),
            self.section.model_copy(update={"patches": ()}),
            DomainSection[FakePatch](header=self.section.header, patches=self.section.patches),
        ):
            with self.subTest(section=section), self.assertRaises((TypeError, ValueError)):
                fingerprint.fingerprint(section)
        self.assertEqual(self.section_codec.calls, ["encode"] * 3)
        self.assertEqual(self.handler.calls, [])
        self.section_codec.encode = lambda section: "not bytes"
        with self.assertRaises(TypeError):
            fingerprint.fingerprint(self.section)

    @staticmethod
    def _complete(coroutine):
        # These ports/fixtures perform no IO. Any real suspension is a test failure.
        # This also avoids creating Windows asyncio's loopback socketpair in contract tests.
        try:
            coroutine.send(None)
        except StopIteration as result:
            return result.value
        finally:
            coroutine.close()
        raise AssertionError("contract fixture unexpectedly suspended")

    def setUp(self) -> None:
        self.key = RegistryKey[PatchSectionRegistry]("test.section")
        self.manifest = FAKE_SECTION_SCHEMA
        self.contract = SectionContract(key=self.key, section_model=FakeSection,
                                        supported_versions=frozenset({1, 2}), manifest=self.manifest)
        self.handler = FakeSectionHandler(self.contract)
        self.section_codec = FakeSectionCodec(self.contract)
        self.section = FakeSection(header=SectionHeader(key=self.key, format_version=1, depends_on=()),
            patches=(FakePatch(header=PatchHeader(ref=PatchRef(operation_id="op", section_key=self.key, ordinal=0),
                format_version=1, depends_on=(), artifacts=()), target=FakeTarget(name="house"),
                change=FakeChange(amount=3), prepared=FakePrepared(values=(1, 2, 3))),))
        self.read_scope = create_autospec(CommitReadScope, instance=True)
        self.scope = create_autospec(CommitScope, instance=True)
        self.scope.read_scope = self.read_scope
        self.publication = WorldPublicationRef(world_uid="world", publication_id="p", pack_hash="a" * 64,
            snapshot_head=None, active_timeline_id="timeline", gameplay_started=True)
        self.context = SnapshotValidationContext(operation_id="op", expected_world=self.publication,
            expected_players=(), resolved_dependencies=(), read_scope=self.read_scope,
            admitted_sections=create_autospec(AdmittedSectionView, instance=True))

    def test_explicit_registration_preserves_subtype_fields_and_dispatches(self) -> None:
        registry = SectionRegistry(FakeSectionRefused)
        with self.assertRaises(ValueError):
            registry.resolve(self.section)
        with self.assertRaises(TypeError):
            registry.register(self.contract, object(), self.section_codec)
        registry.register(self.contract, self.handler, self.section_codec)
        self.assertEqual(self.handler.calls, [])  # constructors/registration do not execute domain work
        bound = registry.resolve(self.section)
        encoded = registry.resolve_codec(self.section).encode(self.section)
        decoded = registry.require_codec(self.key).decode(encoded, 1)
        self.assertIs(type(decoded), FakeSection)
        self.assertEqual(decoded, self.section)
        self.assertEqual(decoded.patches[0].prepared.values, (1, 2, 3))
        self._complete(bound.validate(self.section, self.context))
        snapshot = WorldSnapshotRef(world_uid="world", timeline_id="timeline", snapshot_id="tick")
        target = self.publication.model_copy(update={"publication_id": "q", "snapshot_head": snapshot})
        apply_context = SnapshotApplyContext(validation=self.context, world_snapshot=snapshot,
            player_snapshots=(), scope=self.scope, next_publication=target)
        self.assertIs(apply_context.next_publication, target)
        receipt = self._complete(bound.apply(self.section, apply_context))
        self.assertEqual(receipt.section_key, self.key)
        self.assertEqual(self.handler.calls, ["validate", "apply"])
        self.assertEqual(self.section_codec.calls, ["encode", "decode"])
        self.assertFalse(hasattr(bound, "encode"))
        self.assertFalse(hasattr(registry.require_codec(self.key), "apply"))
        self.assertEqual(registry.require_codec(self.key).manifest, self.manifest)

    def test_runtime_target_must_match_assigned_snapshot_and_pinned_base(self):
        snapshot = WorldSnapshotRef(world_uid="world", timeline_id="timeline", snapshot_id="tick")
        target = self.publication.model_copy(update={"publication_id": "q", "snapshot_head": snapshot})
        context = SnapshotApplyContext(self.context, snapshot, (), self.scope, target)
        foreign = snapshot.model_copy(update={"world_uid": "another"})
        for changes in ({"publication_id": "p"}, {"snapshot_head": None}, {"pack_hash": "b" * 64},
                        {"active_timeline_id": "another"}, {"world_uid": "another", "snapshot_head": foreign}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(context, next_publication=target.model_copy(update=changes))
        with self.assertRaises(TypeError):
            replace(context, next_publication=snapshot)

    def test_codec_binding_failures_leave_registry_unchanged(self):
        registry = SectionRegistry(FakeSectionRefused)
        manifest = registry.manifest
        for codec, error in ((object(), TypeError),
                             (FakeSectionCodec(replace(self.contract)), ValueError)):
            with self.subTest(codec=codec), self.assertRaises(error):
                registry.register(self.contract, self.handler, codec)
            self.assertIs(registry.manifest, manifest)
            for lookup in (registry.require, registry.require_codec):
                with self.assertRaises(ValueError):
                    lookup(self.key)
        registry.register(self.contract, self.handler, self.section_codec)
        behavior, representation = registry.require(self.key), registry.require_codec(self.key)
        manifest = registry.manifest
        with self.assertRaises(ValueError):
            registry.register(self.contract, self.handler, self.section_codec)
        self.assertIs(registry.require(self.key), behavior)
        self.assertIs(registry.require_codec(self.key), representation)
        self.assertIs(registry.manifest, manifest)
        self.assertEqual(self.handler.calls, [])
        self.assertEqual(self.section_codec.calls, [])

    def test_representation_preserves_bytes_without_semantic_dispatch(self):
        registry = SectionRegistry(FakeSectionRefused)
        registry.register(self.contract, self.handler, self.section_codec)
        codec = registry.resolve_codec(self.section)
        payload = codec.encode(self.section)
        self.assertEqual(payload, canonical_encode(self.section, self.manifest))
        self.assertEqual(codec.decode(payload, 1), self.section)
        self.assertEqual(self.handler.calls, [])
        self.section_codec.encode = lambda section: "not bytes"
        with self.assertRaises(TypeError):
            codec.encode(self.section)

    def test_duplicate_wrong_binding_models_keys_and_versions_fail_before_handler(self) -> None:
        registry = SectionRegistry(FakeSectionRefused)
        registry.register(self.contract, self.handler, self.section_codec)
        with self.assertRaises(ValueError):
            registry.register(self.contract, self.handler, self.section_codec)
        other_contract = replace(self.contract, key=RegistryKey[PatchSectionRegistry]("other"))
        with self.assertRaises(ValueError):
            SectionRegistry(FakeSectionRefused).register(other_contract, self.handler, self.section_codec)
        with self.assertRaises(ValueError):
            registry.register(other_contract, FakeSectionHandler(other_contract), FakeSectionCodec(other_contract))
        invalid_sections = (
            self.section.model_copy(update={"header": self.section.header.model_copy(update={"format_version": 3})}),
            self.section.model_copy(update={"header": self.section.header.model_copy(update={"key": other_contract.key})}),
            self.section.model_copy(update={"patches": []}),
            DomainSection[FakePatch](header=self.section.header, patches=self.section.patches),
        )
        bound = registry.require(self.key)
        for section in invalid_sections:
            with self.subTest(section=section):
                with self.assertRaises((ValueError, TypeError, ValidationError)):
                    registry.resolve(section)
                with self.assertRaises((ValueError, TypeError, ValidationError)):
                    registry.resolve_codec(self.section).encode(section)
                with self.assertRaises((ValueError, TypeError, ValidationError)):
                    self._complete(bound.validate(section, self.context))
        for version in (0, 3, True, "1"):
            with self.assertRaises(ValueError):
                registry.require_codec(self.key).decode(b"bad", version)
        self.assertEqual(self.handler.calls, [])

    def test_section_contract_requires_concrete_frozen_strict_model_and_manifest(self) -> None:
        for changes in ({"section_model": DomainSection}, {"section_model": FakePrepared},
                        {"section_model": DomainSection[BaseModel]},
                        {"supported_versions": frozenset()}, {"supported_versions": frozenset({True})},
                        {"supported_versions": {1}}, {"manifest": CanonicalSchemaManifest(entries=())}):
            with self.subTest(changes=changes), self.assertRaises((ValueError, TypeError, ValidationError)):
                replace(self.contract, **changes)
        with self.assertRaises(FrozenInstanceError):
            self.contract.key = "changed"

    def test_decoded_wrong_model_or_key_is_rejected(self) -> None:
        registry = SectionRegistry(FakeSectionRefused)
        registry.register(self.contract, self.handler, self.section_codec)
        bound = registry.resolve(self.section)
        wrong = self.section.model_copy(update={"header": self.section.header.model_copy(
            update={"key": RegistryKey[PatchSectionRegistry]("other")})})
        with self.assertRaises(ValueError):
            registry.require_codec(self.key).decode(canonical_encode(wrong, self.manifest), 1)
        self.section_codec.decode = lambda payload, version: FakePrepared(values=())
        with self.assertRaises(TypeError):
            registry.require_codec(self.key).decode(canonical_encode(self.section, self.manifest), 1)

    def test_runtime_capabilities_are_abstract_opaque_and_read_is_not_write(self) -> None:
        for scope_type in (CommitReadScope, CommitScope):
            with self.assertRaises(TypeError):
                scope_type()
            self.assertNotIn("connection", dir(scope_type))
            self.assertNotIn("commit", dir(scope_type))
            self.assertNotIn("transaction", dir(scope_type))
        self.assertFalse(issubclass(CommitReadScope, CommitScope))
        self.assertFalse(hasattr(self.context, "scope"))
        self.assertFalse(hasattr(self.context, "connection"))
        with self.assertRaises(FrozenInstanceError):
            self.context.operation_id = "other"

    def test_artifact_explicit_binding_and_content_dispatch(self) -> None:
        contract = ArtifactFormatContract(key=RegistryKey[ArtifactFormatRegistry]("test.blob"),
            kind=ArtifactKind.BLOB, supported_versions=frozenset({1}), content_model=bytes,
            encode=lambda content: content, decode=lambda payload, version: payload)
        backend = create_autospec(ArtifactBackend, instance=True)
        backend.contract = contract
        registry = ArtifactFormatRegistryBinding()
        with self.assertRaises(ValueError):
            registry.resolve(contract)
        with self.assertRaises(TypeError):
            registry.register(contract, object())
        registry.register(contract, backend)
        backend.write.assert_not_called()
        backend.verify.assert_not_called()
        self.assertIs(registry.resolve(contract), backend)
        self.assertEqual(registry.encode(contract, b"content"), b"content")
        self.assertEqual(registry.decode(contract, b"content", 1), b"content")
        ref = ArtifactRef(kind=ArtifactKind.BLOB, format_key=contract.key, format_version=1,
                          content_hash="b" * 64, nbytes=7)
        self._complete(registry.verify(ref))
        self._complete(registry.delete(ref))
        backend.verify.assert_awaited_once_with(ref)
        backend.delete.assert_awaited_once_with(ref)
        self.assertEqual(registry.metadata(contract.key).supported_versions, frozenset({1}))

    def test_artifact_registry_rejects_duplicate_wrong_contract_content_and_descriptor(self) -> None:
        contract = ArtifactFormatContract(key=RegistryKey[ArtifactFormatRegistry]("test.blob"),
            kind=ArtifactKind.BLOB, supported_versions=frozenset({1}), content_model=bytes,
            encode=lambda content: content, decode=lambda payload, version: payload)
        backend = create_autospec(ArtifactBackend, instance=True)
        backend.contract = contract
        registry = ArtifactFormatRegistryBinding()
        registry.register(contract, backend)
        with self.assertRaises(ValueError):
            registry.register(contract, backend)
        different = replace(contract)
        with self.assertRaises(TypeError):
            registry.resolve(different)
        with self.assertRaises(ValueError):
            ArtifactFormatRegistryBinding().register(different, backend)
        with self.assertRaises(TypeError):
            registry.encode(contract, FakePrepared(values=()))
        for version in (0, 2, True, "1"):
            with self.assertRaises(ValueError):
                registry.decode(contract, b"data", version)
        for changes in ({"kind": ArtifactKind.SQL_ROWS, "row_count": 1}, {"format_version": 2},
                        {"format_key": RegistryKey[ArtifactFormatRegistry]("unknown")}):
            ref = ArtifactRef.model_validate(dict(kind=ArtifactKind.BLOB, format_key=contract.key,
                format_version=1, content_hash="a" * 64, nbytes=3))
            ref = ref.model_copy(update=changes)
            with self.subTest(changes=changes):
                with self.assertRaises(ArtifactContentUnavailable) as caught:
                    self._complete(registry.verify(ref))
                self.assertIs(caught.exception.code, ArtifactVerificationCode.UNSUPPORTED_FORMAT)
                self.assertEqual(caught.exception.ref, ref)
        backend.verify.assert_not_called()

    def test_artifact_rowset_model_binding_and_codec_output_validation(self) -> None:
        contract = ArtifactFormatContract(key=RegistryKey[ArtifactFormatRegistry]("test.rows"),
            kind=ArtifactKind.SQL_ROWS, supported_versions=frozenset({1}), content_model=FakePrepared,
            encode=lambda content: content.model_dump_json().encode(),
            decode=lambda payload, version: FakePrepared.model_validate_json(payload),
            row_count=lambda content: len(content.values))
        backend = create_autospec(ArtifactBackend, instance=True)
        backend.contract = contract
        registry = ArtifactFormatRegistryBinding()
        registry.register(contract, backend)
        content = FakePrepared(values=(1, 2))
        self.assertEqual(registry.decode(contract, registry.encode(contract, content), 1), content)
        with self.assertRaises(ValidationError):
            registry.encode(contract, content.model_copy(update={"values": [1, 2]}))
        for changes in ({"content_model": bytes}, {"content_model": BaseModel},
                        {"kind": ArtifactKind.BLOB}, {"supported_versions": frozenset({0})}):
            with self.assertRaises((ValueError, TypeError, ValidationError)):
                replace(contract, **changes)
        invalid_codec = replace(contract, encode=lambda value: "not bytes")
        invalid_backend = create_autospec(ArtifactBackend, instance=True)
        invalid_backend.contract = invalid_codec
        registry = ArtifactFormatRegistryBinding()
        registry.register(invalid_codec, invalid_backend)
        with self.assertRaises(TypeError):
            registry.encode(invalid_codec, content)

    def test_application_ports_have_no_concrete_storage_or_service_imports(self) -> None:
        root = Path(__file__).resolve().parents[3] / "app" / "application"
        logging_api = {
            "worldSnapshot/logging/snapshotLog.py": {
                "app.core.logging.contracts": {"LogConsumer", "UnknownLogConsumerError"},
                "app.core.logging.consumers": {"get_consumer_logger"},
            },
            "artifacts/logging/artifactLog.py": {
                "app.core.logging.contracts": {"LogConsumer", "UnknownLogConsumerError"},
                "app.core.logging.consumers": {"get_consumer_logger"},
            },
        }
        for namespace in ("patch", "worldSnapshot", "artifacts", "publication"):
            for source in (root / namespace).rglob("*.py"):
                path = source.relative_to(root).as_posix()
                tree = ast.parse(source.read_text(encoding="utf-8"))
                if source.name == "__init__.py":
                    self.assertEqual(tree.body, [])
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                        allowed = logging_api.get(path, {}).get(node.module)
                        if allowed is not None:
                            self.assertLessEqual({alias.name for alias in node.names}, allowed, source)
                            continue
                    imports = ([node.module or ""] if isinstance(node, ast.ImportFrom) else
                               [alias.name for alias in node.names] if isinstance(node, ast.Import) else [])
                    for name in imports:
                        if (source.relative_to(root).as_posix() in {"worldSnapshot/service/snapshotMetadataBuilder.py",
                                                               "worldSnapshot/service/worldSnapshotService.py"}
                                and name == "app.core.validatorAggregationHelper"):
                            continue
                        if path in logging_api and name in ("logging", "app.core.logLevel"):
                            continue
                        self.assertFalse(any(name == prefix or name.startswith(prefix + ".")
                            for prefix in ("app.db", "app.core", "app.storage", "sqlite3", "aiosqlite", "logging")), source)
                        if ".service." not in name:
                            continue
                        if path.startswith("worldSnapshot/service/") and name.startswith("app.application.worldSnapshot.service."):
                            continue
                        allowed_service_imports = {
                            "worldSnapshot/validation/snapshotSectionValidation.py": {
                                "app.application.worldSnapshot.service.attemptContextBuilder",
                                "app.application.worldSnapshot.service.snapshotAttemptErrors",
                            },
                            "artifacts/staging/artifactStaging.py": {"app.application.publication.service.operationLedger"},
                        }
                        self.assertIn(name, allowed_service_imports.get(path, set()), source)

    def test_metadata_builder_merges_pinned_state_and_partitions_tick_receipts(self):
        from app.application.worldSnapshot.service.snapshotMetadataBuilder import SnapshotMetadataBuilder, SnapshotMetadataFailure
        from app.application.worldSnapshot.validation.retentionClosure import retention_closure
        from app.dataModel.patch.results.sectionResult import SectionApplyReceipt
        from app.dataModel.worldSnapshot.identity.publication import PlayerHeadExpectation
        from app.dataModel.worldSnapshot.identity.refs import PlayerSnapshotRef
        from app.dataModel.worldSnapshot.metadata.envelope import WorldSnapshotMetadata
        from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef
        from app.dataModel.worldSnapshot.sections.retention import SectionStateRetention, SectionHistoryRetention
        from tests.snapshotCore.support.artifactFixtures import descriptor
        from tests.snapshotCore.support.fixtures import STAMP
        from unittest.mock import patch

        parent = WorldSnapshotRef(world_uid="world", timeline_id="timeline", snapshot_id="old")
        world = parent.model_copy(update={"snapshot_id": "tick"})
        player = PlayerSnapshotRef(player_uid="p1", snapshot_id="player")
        expected = self.publication.model_copy(update={"snapshot_head": parent})
        target = expected.model_copy(update={"publication_id": "next", "snapshot_head": world})
        validation = replace(self.context, expected_world=expected,
            expected_players=(PlayerHeadExpectation(player_uid="p1", expected_head=None),))
        ctx = SnapshotApplyContext(validation, world, (player,), self.scope, target)
        a, b, shared, historic = (descriptor(name) for name in ("a", "b", "shared", "historic"))
        old = SectionStateRetention(state=SectionStateRef(snapshot=parent, section_key=self.key, format_version=1),
                                    artifacts=(a, shared))
        unchanged = SectionStateRetention(state=old.state.model_copy(update={"section_key": "unchanged"}),
                                          artifacts=(b, shared))
        base = WorldSnapshotMetadata(ref=parent, parent=None, operation_id="prior", turn_id=1,
            created_at=STAMP, envelope_format_version=1, base_pack_hash="a"*64, states=(old, unchanged),
            history=(SectionHistoryRetention(history=SectionHistoryRef(snapshot=parent, section_key=self.key,
                      format_version=1), artifacts=(historic,)),))
        state = SectionStateRetention(state=old.state.model_copy(update={"snapshot": world}), artifacts=(shared,))
        event = SectionHistoryRetention(history=SectionHistoryRef(snapshot=player, section_key=self.key,
                                        format_version=1), artifacts=(a,))
        receipt = SectionApplyReceipt(section_key=self.key, changed=(self.section.patches[0].header.ref,),
                                      states=(state,), history=(event,))

        def build(receipts, bases):
            return SnapshotMetadataBuilder.build(ctx, 2, STAMP, receipts, bases)

        w, p = build((receipt,), {parent: base})
        self.assertEqual((w.ref, w.parent, w.states, w.history), (world, parent, (state, unchanged), ()))
        self.assertEqual((p.ref, p.parent, p.states, p.history), (player, None, (), (event,)))
        self.assertEqual(retention_closure(w), (shared, b))
        self.assertEqual(retention_closure(p), (a,))
        noop, _ = build((), {parent: base})
        self.assertEqual(noop.states, base.states)
        self.assertEqual(noop.history, ())
        self.assertEqual(retention_closure(noop), (a, shared, b))

        def diagnostics(call):
            with self.assertRaises(SnapshotMetadataFailure) as failure:
                call()
            from app.dataModel.worldSnapshot.metadata.metadataIssues import SnapshotMetadataRelationIssue
            for issue in failure.exception.diagnostics:
                if isinstance(issue, SnapshotMetadataRelationIssue):
                    self.assertEqual(set(issue.model_dump()), {"details", "message"})
            return [(issue.code.removeprefix("snapshot.metadata."), issue.diagnostic_path)
                    for issue in failure.exception.diagnostics]

        inherited = receipt.model_copy(update={"changed": (), "states": (old,)})
        self.assertEqual(build((inherited,), {parent: base})[0].states, base.states)
        for artifacts in ((), (a,), (a, shared, b)):
            invalid = inherited.model_copy(update={"states": (old.model_copy(update={"artifacts": artifacts}),)})
            self.assertEqual(diagnostics(lambda: build((invalid,), {parent: base})),
                             [("unreachable_state", ("receipts", 0, "states", 0, "state", "snapshot"))])
        foreign = event.model_copy(update={"history": event.history.model_copy(update={"snapshot": parent})})
        bad = receipt.model_copy(update={"changed": (), "history": (foreign,)})
        with patch("app.application.worldSnapshot.service.snapshotMetadataBuilder.validate_receipt_provenance") as next_stage:
            self.assertEqual(diagnostics(lambda: build((bad,), {})), [
                ("missing_base", ("bases", "old")),
                ("foreign_history", ("receipts", 0, "history", 0, "history", "snapshot")),
                ("noop_state", ("receipts", 0, "states", 0, "state", "snapshot"))])
            next_stage.assert_not_called()
        for assigned, codes in (((), ["missing_player"]),
                                ((player.model_copy(update={"player_uid": "guest"}),), ["unexpected_player", "missing_player"])):
            direct = replace(ctx, player_snapshots=assigned)
            self.assertEqual([code for code, _ in diagnostics(
                lambda: SnapshotMetadataBuilder.build(direct, 2, STAMP, (), {parent: base}))], codes)
        self_parent = replace(ctx, validation=replace(validation, expected_world=expected.model_copy(
            update={"snapshot_head": world})))
        self.assertEqual(diagnostics(lambda: SnapshotMetadataBuilder.build(self_parent, 2, STAMP, (),
            {world: base.model_copy(update={"ref": world})})), [("self_parent", ("parents", "tick"))])

        mixed = receipt.model_copy(update={"states": (old, state)})
        self.assertEqual(diagnostics(lambda: build((mixed,), {parent: base})),
                         [("invalid_receipt", ("receipts", 0)), ("superseded_state", ("receipts", 0, "states", 0))])
        self.assertEqual(diagnostics(lambda: build((mixed,), {})),
                         [("missing_base", ("bases", "old")), ("invalid_receipt", ("receipts", 0)),
                          ("superseded_state", ("receipts", 0, "states", 0))])
        empty_heads = replace(ctx, validation=replace(validation,
            expected_world=expected.model_copy(update={"snapshot_head": None})))
        cross_owner = receipt.model_copy(update={"states": (old,
            state.model_copy(update={"state": state.state.model_copy(update={"snapshot": player})}))})
        self.assertEqual(diagnostics(lambda: SnapshotMetadataBuilder.build(empty_heads, 2, STAMP, (cross_owner,), {})),
                         [("unreachable_state", ("receipts", 0, "states", 0, "state", "snapshot"))])
        partial = receipt.model_copy(update={"history": (None, foreign)})
        self.assertEqual(diagnostics(lambda: build((partial,), {parent: base})), [
            ("invalid_receipt", ("receipts", 0, "history", 0)),
            ("foreign_history", ("receipts", 0, "history", 1, "history", "snapshot"))])
        corrupt = receipt.model_copy(update={"history": (foreign.model_copy(update={"artifacts": (None,)}),)})
        self.assertEqual(diagnostics(lambda: build((corrupt,), {parent: base})), [
            ("invalid_receipt", ("receipts", 0, "history", 0, "artifacts", 0)),
            ("foreign_history", ("receipts", 0, "history", 0, "history", "snapshot"))])
