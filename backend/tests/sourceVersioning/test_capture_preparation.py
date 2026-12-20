"""Real Source and Artifacts values at the two G0 boundaries before A."""

import unittest
from functools import partial
from pathlib import Path
from unittest.mock import Mock, patch

from pydantic import ValidationError

from app.application.artifacts.contracts.formatBackend import ArtifactFormatContract
from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.artifactDescriptor import ArtifactDescriptorBuilder
from app.application.artifacts.storage.artifactLeases import IArtifactLeases
from app.application.worldData.sourceVersioning.capture.candidate import SourceProofClosureCollector
from app.application.worldData.sourceVersioning.capture.formats import (
    CAPTURE, CODEC, COLLECTION, WITNESS, decode_witness, witness_ref, witness_rows,
)
from app.application.worldData.sourceVersioning.capture.preparation import SourceCaptureFinalizer, prepare_capture
from app.application.worldData.sourceVersioning.capture.revisionObservation import (
    SourceCaptureObservation, SourceCaptureState, check_capture_revisions,
)
from app.dataModel.artifacts.lifecycle.lease import OperationLeaseRef
from app.dataModel.artifacts.lifecycle.operation.kinds import OperationKind
from app.dataModel.artifacts.read.groupRead import (
    ArtifactBlobValue, ArtifactGroupReadInput, ArtifactGroupReadLimits, ArtifactGroupReadOutput,
)
from app.dataModel.artifacts.references import ArtifactFormatKey, ArtifactKind, ArtifactRef
from app.dataModel.encoding.decodeLimits import DecodeLimits
from app.dataModel.registryKey import RegistryKey
from app.dataModel.sourceVersioning.capture.preparation import (
    SourceCaptureNodeError, SourceCapturePreparation, SourceCapturePreparationInput,
)
from app.dataModel.sourceVersioning.sourceBodyVersion import SourceCollectionVersion
from app.dataModel.sourceVersioning.sourceCapture import SourceCapture
from app.dataModel.sourceVersioning.sourceCaptureRef import SourceCaptureRef
from app.dataModel.sourceVersioning.sourceCaptureUsage import SourceCaptureUsage
from app.dataModel.sourceVersioning.sourceCaptureWitness import SourceCaptureWitness
from app.dataModel.sourceVersioning.sourceCollection import SourceCollectionBody
from app.dataModel.sourceVersioning.sourceDependencies import SourceDependencySet
from app.dataModel.sourceVersioning.sourceDescriptor import (
    SourceCollectionOrder, SourceDescriptorCategory as Category, SourceDescriptorDefinition,
    SourceDescriptorRegistry, SourceDescriptorScope, SourceMemberKeyKind,
)
from app.dataModel.sourceVersioning.sourceDurableProof import SourceDurableProof
from app.dataModel.sourceVersioning.sourceErrors import SourceFailure, SourceLogicCode as Code, SourceOperation
from app.dataModel.sourceVersioning.sourceObjectId import SourceCollectionId, SourceSettingsId
from app.dataModel.sourceVersioning.sourceObjectRevision import SourceRevision
from app.dataModel.sourceVersioning.sourceVersionRef import SourceCollectionVersionRef
from app.encoding.canonicalCodec import content_digest
from app.storage.artifacts.blobBackend import ContentAddressedBlobBackend


def blob(key: ArtifactFormatKey, payload: bytes) -> ArtifactBlobValue:
    return ArtifactBlobValue(ref=ArtifactRef(kind=ArtifactKind.BLOB, format_key=key, format_version=1,
        content_hash=content_digest(payload).hex(), nbytes=len(payload)), payload=payload)


class CapturePreparationTests(unittest.TestCase):
    def setUp(self) -> None:
        member = SourceDescriptorDefinition(key=RegistryKey("settings"), category=Category.SETTINGS,
            scope=SourceDescriptorScope.WORLD, key_kind=SourceMemberKeyKind.NONE,
            collection_order=None, member_descriptors=())
        collection = SourceDescriptorDefinition(key=RegistryKey("all_settings"), category=Category.COLLECTION,
            scope=SourceDescriptorScope.WORLD, key_kind=SourceMemberKeyKind.NONE,
            collection_order=SourceCollectionOrder.SET, member_descriptors=(member.key,))
        self.collector = SourceProofClosureCollector(SourceDescriptorRegistry(entries=(member, collection)))
        self.finalizer = SourceCaptureFinalizer(self.collector)
        self.limits = DecodeLimits(max_bytes=65536, max_nodes=4096, max_depth=64, max_items=256)
        self.lease = OperationLeaseRef(operation_id="l", world_uid="w", kind=OperationKind.SNAPSHOT_APPLY,
                                      preparation_fingerprint="a" * 64, fence=1)
        self.read_limits = ArtifactGroupReadLimits(max_objects=5, max_bytes_per_ref=65536, max_rows_per_ref=1,
                                                   max_total_bytes=131072, max_total_rows=1)
        self.collection_id = SourceCollectionId(kind=Category.COLLECTION, world_uid="w", descriptor=collection.key)
        self.body = SourceCollectionBody(collection=self.collection_id, members=())
        self.rb = blob(COLLECTION, CODEC.encode(self.body))
        self.source = SourceCollectionVersionRef(collection_id=self.collection_id,
            revision=SourceRevision(seq=3, content_hash="b" * 64))
        self.mapping = SourceCollectionVersion(source=self.source, body=self.rb.ref)
        self.capture = SourceCapture(world_uid="w", objects=(), collections=(self.mapping,))
        self.rc = blob(CAPTURE, CODEC.encode(self.capture))
        self.witness = SourceCaptureWitness(capture_uid="c", world_uid="w", capture_body=self.rc.ref)
        self.identity = SourceCaptureRef(world_uid="w", artifact=witness_ref(self.witness))
        self.new = SourceCaptureObservation("c", SourceCaptureState.ABSENT, None, None)
        self.replay = SourceCaptureObservation("c", SourceCaptureState.PRESENT, self.identity, self.witness)
        self.request = self.input(self.rb, self.rc, self.rc)

    def input(self, *values: ArtifactBlobValue) -> SourceCapturePreparationInput:
        read = ArtifactGroupReadInput(lease=self.lease, limits=self.read_limits,
                                      body_refs=tuple(value.ref for value in values))
        data = ArtifactGroupReadOutput(request=read, values=tuple(dict.fromkeys(values)))
        return SourceCapturePreparationInput(witness=self.witness, data=data)

    def prepare(self, request: SourceCapturePreparationInput, observation: SourceCaptureObservation,
                ) -> SourceCapturePreparation | SourceFailure:
        return prepare_capture(request, limits=self.limits, finalizer=self.finalizer,
            observation=observation, objects_current=(),
            collections_current=((self.source, self.mapping),) if observation is self.new else ())

    def failure(self, result: SourceCapturePreparation | SourceFailure) -> SourceFailure:
        if not isinstance(result, SourceFailure):
            self.fail("expected SourceFailure")
        self.assertEqual(result.operation, SourceOperation.FINALIZE_CAPTURE)
        self.assertTrue(all(x.group_index is None and x.use_index is None for x in result.logic_issues))
        error = SourceCaptureNodeError(error=result)
        self.assertEqual(SourceCaptureNodeError.model_validate_json(error.model_dump_json()), error)
        return result

    def test_new_and_exact_replay_call_collector_once(self) -> None:
        request = SourceCapturePreparationInput.model_validate_json(self.request.model_dump_json())
        self.assertEqual(request.data.request.body_refs, (self.rb.ref, self.rc.ref, self.rc.ref))
        self.assertEqual(request.data.values, (self.rb, self.rc))
        for observation in (self.new, self.replay):
            with patch.object(self.collector, "collect_candidate", wraps=self.collector.collect_candidate) as collect:
                result = self.prepare(request, observation)
                collect.assert_called_once()
            if not isinstance(result, SourceCapturePreparation):
                self.fail(str(result))
            self.assertEqual(result.body_refs, (self.rc.ref, self.rb.ref))
            self.assertEqual(result.capture, self.capture)
            self.assertEqual(result.witness, self.witness)
            payload = CODEC.encode(self.witness)
            self.assertEqual(result.witness_ref, ArtifactRef(kind=ArtifactKind.SQL_ROWS, format_key=WITNESS,
                format_version=1, content_hash=content_digest(payload).hex(), nbytes=len(payload), row_count=1))
            self.assertEqual(SourceCapturePreparation.model_validate_json(result.model_dump_json()), result)
            self.assertNotEqual(result.witness_ref, witness_ref(self.witness.model_copy(update={"capture_uid": "d"})))

    def test_local_blob_bindings_and_single_row_projection(self) -> None:
        registry = ArtifactFormatRegistryBinding()
        for key, value in ((CAPTURE, self.rc), (COLLECTION, self.rb)):
            contract = ArtifactFormatContract[bytes](key=key, kind=ArtifactKind.BLOB, content_model=bytes,
                supported_versions=frozenset({1}), encode=bytes, decode=lambda payload, _: payload)
            backend = ContentAddressedBlobBackend(Path.cwd(), contract, Mock(spec=IArtifactLeases))
            registry.register(contract, backend)
            self.assertEqual(ArtifactDescriptorBuilder(contract, 1, registry).build(value.payload), value.ref)
            self.assertEqual(registry.decode(contract, value.payload, 1), value.payload)
            with self.assertRaises(ValueError):
                registry.register(contract, backend)
            with self.assertRaises(ValueError):
                registry.validate(value.ref.model_copy(update={"format_version": 2}))
        with self.assertRaisesRegex(ValueError, "registered contract instance"):
            ArtifactFormatRegistryBinding().register(ArtifactFormatContract[bytes](
                key=CAPTURE, kind=ArtifactKind.BLOB, content_model=bytes, supported_versions=frozenset({1}),
                encode=bytes, decode=lambda payload, _: payload), backend)

        rows = ArtifactFormatContract[SourceCaptureWitness](key=WITNESS, kind=ArtifactKind.SQL_ROWS,
            supported_versions=frozenset({1}), content_model=SourceCaptureWitness, encode=CODEC.encode,
            decode=partial(decode_witness, limits=self.limits), row_count=witness_rows)
        self.assertEqual(rows.decode(rows.encode(self.witness), 1), self.witness)
        self.assertEqual(witness_rows(self.witness), self.identity.artifact.row_count)
        with self.assertRaises(ValueError):
            rows.decode(rows.encode(self.witness), 2)

    def test_single_use_retains_collection_revision(self) -> None:
        result = self.prepare(self.request, self.replay)
        if not isinstance(result, SourceCapturePreparation):
            self.fail(str(result))
        use = SourceCaptureUsage(capture=self.identity, dependencies=SourceDependencySet(
            objects=(), collections=(result.capture.collections[0].source,)))
        proof = SourceDurableProof(schema_version=1, world_uid="w", uses=(use,))
        restored = SourceDurableProof.model_validate_json(proof.model_dump_json())
        self.assertEqual(restored.uses[0].dependencies.collections, (self.source,))

    def test_transitive_graph_dedup_and_missing_admission(self) -> None:
        leaf = blob(COLLECTION, b"leaf").ref
        root, child = self.rc.ref, self.rb.ref
        graph = ((root, (child,)), (child, (leaf, leaf)), (leaf, ()))
        for allowed in ((root, child, leaf, leaf), (root, child)):
            refs, values, entries, admission, issues = self.collector.collect_candidate(
                self.witness, capture=self.capture, collections=((self.mapping, self.body),),
                dependencies=graph, admitted_refs=allowed)
            self.assertEqual((values, entries, issues), ((), (), ()))
            if leaf in allowed:
                self.assertEqual(refs, tuple(sorted((root, child, leaf), key=CODEC.encode)))
                self.assertEqual(admission, ())
            else:
                self.assertEqual(refs, ())
                self.assertEqual(admission, ((self.witness, leaf),))

    def test_wrong_world_and_unsupported_collection_version(self) -> None:
        other = self.witness.model_copy(update={"world_uid": "other"})
        wrong = self.failure(self.prepare(self.request.model_copy(update={"witness": other}), self.new))
        self.assertEqual([x.code for x in wrong.logic_issues], [Code.WRONG_WORLD])
        rb = self.rb.model_copy(update={"ref": self.rb.ref.model_copy(update={"format_version": 2})})
        mapping = SourceCollectionVersion(source=self.source, body=rb.ref)
        capture = SourceCapture(world_uid="w", objects=(), collections=(mapping,))
        rc = blob(CAPTURE, CODEC.encode(capture))
        request = self.input(rc, rb).model_copy(update={
            "witness": self.witness.model_copy(update={"capture_body": rc.ref})})
        failure = self.failure(self.prepare(request, self.new))
        self.assertEqual([(x.code, x.artifact) for x in failure.logic_issues], [(Code.UNSUPPORTED_FORMAT, rb.ref)])

    def test_binary_roundtrip_and_deep_revalidation(self) -> None:
        binary = blob(COLLECTION, b"\x00\xff")
        request = self.input(binary, self.rc)
        restored = SourceCapturePreparationInput.model_validate_json(request.model_dump_json())
        self.assertEqual(restored, request)
        self.assertEqual(restored.data.values[0].payload, b"\x00\xff")
        with self.assertRaises(ValidationError):
            setattr(restored.data.request.lease, "fence", 9)
        with self.assertRaises(ValidationError):
            SourceCapturePreparationInput.model_validate({**request.model_dump(), "extra": True})
        forged = request.model_copy(update={"data": request.data.model_copy(update={"values": ()})})
        with patch.object(self.finalizer, "finalize") as finalize:
            failure = self.failure(self.prepare(forged, self.new))
            finalize.assert_not_called()
        self.assertEqual(failure.field_issues[0].path.projection(), ("data",))

    def test_all_extras_sorted_and_no_false_excess_for_gaps(self) -> None:
        x, y = sorted((blob(COLLECTION, b"x"), blob(COLLECTION, b"y")), key=lambda item: CODEC.encode(item.ref))
        for state in (self.new, self.replay):
            failure = self.failure(self.prepare(self.input(y, self.rb, x, self.rc, y), state))
            self.assertEqual([(i.code, i.artifact, i.source) for i in failure.logic_issues],
                             [(Code.CLOSURE_MISMATCH, v.ref, None) for v in (x, y)])
            failure = self.failure(self.prepare(self.input(self.rc, x), state))
            self.assertEqual([(i.code, i.artifact) for i in failure.logic_issues],
                             [(Code.MATERIALIZED_INPUT_INCOMPLETE, self.rb.ref)])
        with patch.object(self.finalizer, "finalize") as finalize:
            failure = self.failure(self.prepare(self.input(self.rb), self.new))
            finalize.assert_not_called()
        self.assertEqual(failure.logic_issues[0].artifact, self.rc.ref)

    def test_missing_leaf_and_independent_revision_conflict(self) -> None:
        failure = self.failure(self.finalizer.finalize(self.witness, capture=self.capture,
            collections=((self.mapping, self.body),), dependencies=((self.rc.ref, (self.rb.ref,)),),
            admitted_refs=(self.rb.ref, self.rc.ref), observation=self.new, objects_current=(),
            collections_current=((self.source, None),)))
        self.assertEqual([(x.code, x.artifact, x.source) for x in failure.logic_issues], [
            (Code.MATERIALIZED_INPUT_INCOMPLETE, self.rb.ref, None),
            (Code.REVISION_CONFLICT, None, self.source)])
        changed = self.mapping.model_copy(update={"body": self.rc.ref})
        issues = check_capture_revisions(self.capture, objects=(), collections=((self.source, changed),))
        self.assertEqual((issues[0].code, issues[0].artifact), (Code.BODY_MAPPING_CONFLICT, self.rb.ref))
        with self.assertRaises(ValueError):
            check_capture_revisions(self.capture, objects=(), collections=())

    def test_conflict_and_removed_do_not_read_latest(self) -> None:
        removed = SourceCaptureObservation("c", SourceCaptureState.CONTENT_REMOVED, self.identity, None)
        other = self.witness.model_copy(update={"capture_body": blob(CAPTURE, b"other").ref})
        staged = SourceCaptureObservation("c", SourceCaptureState.STAGED_ONLY, None, other)
        for state, code in ((removed, Code.MISSING_BODY), (staged, Code.CAPTURE_ID_CONFLICT)):
            failure = self.failure(self.prepare(self.request, state))
            self.assertEqual([(x.code, x.artifact) for x in failure.logic_issues], [(code, self.identity.artifact)])

    def test_wrong_role_trailing_bytes_and_decode_budget(self) -> None:
        for payload in (self.rb.payload, self.rc.payload + b"!"):
            wrong = blob(CAPTURE, payload)
            request = self.input(wrong).model_copy(update={
                "witness": self.witness.model_copy(update={"capture_body": wrong.ref})})
            failure = self.failure(self.prepare(request, self.new))
            self.assertEqual(failure.logic_issues[0].code, Code.CORRUPT_BODY)
        self.limits = DecodeLimits(max_bytes=1, max_nodes=4096, max_depth=64, max_items=256)
        self.assertEqual(self.failure(self.prepare(self.request, self.new)).logic_issues[0].artifact, self.rc.ref)

    def test_descriptor_and_membership(self) -> None:
        body = SourceCollectionBody(collection=self.collection_id, members=(
            SourceSettingsId(kind=Category.SETTINGS, world_uid="w", descriptor=RegistryKey("other")),))
        rb = blob(COLLECTION, CODEC.encode(body))
        mapping = self.mapping.model_copy(update={"body": rb.ref})
        capture = self.capture.model_copy(update={"collections": (mapping,)})
        rc = blob(CAPTURE, CODEC.encode(capture))
        request = self.input(rc, rb).model_copy(update={
            "witness": self.witness.model_copy(update={"capture_body": rc.ref})})
        failure = self.failure(prepare_capture(request, limits=self.limits, observation=self.new,
            finalizer=self.finalizer, objects_current=(), collections_current=((self.source, mapping),)))
        self.assertEqual([x.code for x in failure.logic_issues], [Code.DESCRIPTOR_MISMATCH, Code.INCOMPLETE_CLOSURE])
