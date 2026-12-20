"""Candidate membership and physical dependencies, without a finalized witness."""

from itertools import pairwise

from app.application.worldData.sourceVersioning.capture.formats import CODEC
from app.application.worldData.sourceVersioning.capture.revisionObservation import issue
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.sourceVersioning.sourceBodyVersion import SourceCollectionVersion
from app.dataModel.sourceVersioning.sourceCapture import SourceCapture
from app.dataModel.sourceVersioning.sourceCaptureWitness import SourceCaptureWitness
from app.dataModel.sourceVersioning.sourceCollection import SourceCollectionBody
from app.dataModel.sourceVersioning.sourceDescriptor import (
    SourceCollectionOrder, SourceDescriptorCategory, SourceDescriptorRegistry,
)
from app.dataModel.sourceVersioning.sourceErrors import SourceLogicCode, SourceLogicIssue
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


type DependencyGraph = tuple[tuple[ArtifactRef, tuple[ArtifactRef, ...]], ...]
type CollectionValues = tuple[tuple[SourceCollectionVersion, SourceCollectionBody], ...]
type CandidateGaps = tuple[tuple[SourceCaptureWitness, ArtifactRef], ...]


def canonical_mappings(capture: SourceCapture) -> bool:
    for mappings in (capture.objects, capture.collections):
        keys = (CODEC.encode(mapping.source) for mapping in mappings)
        if any(left >= right for left, right in pairwise(keys)):
            return False
    return True


def inspect_graph(
    witness: SourceCaptureWitness, roots: tuple[ArtifactRef, ...],
    dependencies: DependencyGraph, admitted_refs: tuple[ArtifactRef, ...],
) -> tuple[set[ArtifactRef], CandidateGaps, CandidateGaps]:
    graph = dict(dependencies)
    if len(graph) != len(dependencies):
        raise ValueError("duplicate dependency parent")
    admitted = set(admitted_refs)
    visited: set[ArtifactRef] = set()
    missing_entries: list[tuple[SourceCaptureWitness, ArtifactRef]] = []
    missing_admission: list[tuple[SourceCaptureWitness, ArtifactRef]] = []
    stack = list(reversed(roots))
    while stack:
        ref = stack.pop()
        if ref in visited:
            continue
        visited.add(ref)
        if ref not in admitted:
            missing_admission.append((witness, ref))
        if ref not in graph:
            missing_entries.append((witness, ref))
        else:
            stack.extend(reversed(graph[ref]))
    return visited, tuple(missing_entries), tuple(missing_admission)


class SourceProofClosureCollector:
    def __init__(self, descriptors: SourceDescriptorRegistry) -> None:
        registry = SourceDescriptorRegistry.model_validate(descriptors, strict=True)
        self._entries = {entry.key: entry for entry in registry.entries}

    def _relations(self, capture: SourceCapture, collections: CollectionValues) -> tuple[SourceLogicIssue, ...]:
        errors = ValidatorAggregationHelper((SourceLogicIssue,))
        objects = {item.source.object_id for item in capture.objects}
        expected = set(capture.collections)
        for mapping, body in collections:
            source = mapping.source
            if mapping not in expected or body.collection != source.collection_id:
                errors.add(issue(SourceLogicCode.BODY_MAPPING_CONFLICT, mapping.body, source))
                continue
            entry = self._entries.get(body.collection.descriptor)
            if entry is None:
                errors.add(issue(SourceLogicCode.UNKNOWN_DESCRIPTOR, source=source))
            elif entry.category is not SourceDescriptorCategory.COLLECTION or any(
                member.descriptor not in entry.member_descriptors
                or self._entries[member.descriptor].category is not member.kind for member in body.members
            ):
                errors.add(issue(SourceLogicCode.DESCRIPTOR_MISMATCH, source=source))
            elif entry.collection_order is SourceCollectionOrder.SET and (
                tuple(sorted(body.members, key=CODEC.encode)) != body.members
            ):
                errors.add(issue(SourceLogicCode.CORRUPT_BODY, mapping.body, source))
            if any(member not in objects for member in body.members):
                errors.add(issue(SourceLogicCode.INCOMPLETE_CLOSURE, mapping.body, source))
        return errors.snapshot()

    def collect_candidate(
        self, witness: SourceCaptureWitness, *, capture: SourceCapture, collections: CollectionValues,
        dependencies: DependencyGraph, admitted_refs: tuple[ArtifactRef, ...],
    ) -> tuple[tuple[ArtifactRef, ...], CandidateGaps, CandidateGaps, CandidateGaps, tuple[SourceLogicIssue, ...]]:
        values = dict(collections)
        if len(values) != len(collections):
            raise ValueError("duplicate materialized collection")
        missing = tuple(dict.fromkeys(
            (witness, mapping.body) for mapping in capture.collections if mapping not in values))
        roots = (witness.capture_body, *(item.body for item in capture.objects),
                 *(item.body for item in capture.collections))
        refs, entries, admission = inspect_graph(witness, roots, dependencies, admitted_refs)
        errors = ValidatorAggregationHelper((SourceLogicIssue,))
        if witness.world_uid != capture.world_uid:
            errors.add(issue(SourceLogicCode.WRONG_WORLD, witness.capture_body))
        if not missing:
            for reason in self._relations(capture, collections):
                errors.add(reason)
        issues = errors.snapshot()
        canonical = () if missing or entries or admission or issues else tuple(sorted(refs, key=CODEC.encode))
        return canonical, missing, entries, admission, issues
