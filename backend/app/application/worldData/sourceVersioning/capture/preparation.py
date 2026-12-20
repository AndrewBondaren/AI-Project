"""Pure preparation on materialized G0 data and a single Source observation.

The observation and current mappings are internal operands. They are never
part of the DAG input and this module does not obtain a storage snapshot.
"""

from pydantic import ValidationError

from app.application.worldData.sourceVersioning.capture.candidate import (
    CollectionValues, DependencyGraph, SourceProofClosureCollector, canonical_mappings,
)
from app.application.worldData.sourceVersioning.capture.formats import CODEC, COLLECTION, decode_body, witness_ref
from app.application.worldData.sourceVersioning.capture.revisionObservation import (
    CollectionObservations, ObjectObservations, SourceCaptureObservation, SourceCaptureState,
    check_capture_revisions, issue,
)
from app.dataModel.artifacts.references import ArtifactKind, ArtifactRef
from app.dataModel.encoding.decodeLimits import DecodeLimits
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.sourceVersioning.capture.preparation import SourceCapturePreparation, SourceCapturePreparationInput
from app.dataModel.sourceVersioning.sourceBodyVersion import SourceCollectionVersion
from app.dataModel.sourceVersioning.sourceCapture import SourceCapture
from app.dataModel.sourceVersioning.sourceCaptureWitness import SourceCaptureWitness
from app.dataModel.sourceVersioning.sourceCollection import SourceCollectionBody
from app.dataModel.sourceVersioning.sourceErrors import (
    SourceFailure, SourceFieldCode, SourceFieldIssue, SourceLogicCode, SourceLogicIssue, SourceOperation,
)
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.encoding.canonicalCodec import CanonicalEncodingError


def _failure(reasons: tuple[SourceLogicIssue, ...]) -> SourceFailure:
    return SourceFailure(operation=SourceOperation.FINALIZE_CAPTURE, field_issues=(),
                         logic_issues=tuple(dict.fromkeys(reasons)))


def _gap(ref: ArtifactRef) -> SourceLogicIssue:
    return issue(SourceLogicCode.MATERIALIZED_INPUT_INCOMPLETE, ref)


class SourceCaptureFinalizer:
    def __init__(self, collector: SourceProofClosureCollector) -> None:
        self._collector = collector

    def finalize(
        self, request: SourceCaptureWitness, *, capture: SourceCapture, collections: CollectionValues,
        dependencies: DependencyGraph, admitted_refs: tuple[ArtifactRef, ...],
        observation: SourceCaptureObservation, objects_current: ObjectObservations,
        collections_current: CollectionObservations,
        materialization_issues: tuple[SourceLogicIssue, ...] = (),
    ) -> SourceCapturePreparation | SourceFailure:
        if observation.capture_uid != request.capture_uid:
            raise ValueError("observation addresses another uid")
        errors = ValidatorAggregationHelper((SourceLogicIssue,))
        for reason in materialization_issues:
            errors.add(reason)
        if not canonical_mappings(capture):
            errors.add(issue(SourceLogicCode.CORRUPT_BODY, request.capture_body))
            return _failure(errors.snapshot())
        expected = witness_ref(request)
        identity = observation.identity
        if ((identity is not None and (identity.world_uid != request.world_uid or identity.artifact != expected))
                or (observation.content is not None and observation.content != request)):
            errors.add(issue(SourceLogicCode.CAPTURE_ID_CONFLICT, expected))
            return _failure(errors.snapshot())
        if observation.state is SourceCaptureState.CONTENT_REMOVED:
            errors.add(issue(SourceLogicCode.MISSING_BODY, expected))
            return _failure(errors.snapshot())
        replay = observation.state is SourceCaptureState.PRESENT
        if replay and (objects_current or collections_current):
            raise ValueError("historical replay cannot use current mappings")

        refs: tuple[ArtifactRef, ...] = ()
        if not materialization_issues:
            refs, missing, entries, admission, issues = self._collector.collect_candidate(
                request, capture=capture, collections=collections, dependencies=dependencies,
                admitted_refs=admitted_refs)
            for _, ref in dict.fromkeys((*missing, *entries, *admission)):
                errors.add(_gap(ref))
            for reason in issues:
                errors.add(reason)
            if not (missing or entries or admission or issues):
                admitted = set(admitted_refs)
                required = set(refs)
                if not required or not required.issubset(admitted):
                    raise RuntimeError("collector returned an incomplete success")
                for extra in sorted(admitted - required, key=CODEC.encode):
                    errors.add(issue(SourceLogicCode.CLOSURE_MISMATCH, extra))
        if not replay:
            for reason in check_capture_revisions(capture, objects=objects_current, collections=collections_current):
                errors.add(reason)
        if reasons := errors.snapshot():
            return _failure(reasons)
        return SourceCapturePreparation(witness=request, witness_ref=expected, capture=capture, body_refs=refs)


def prepare_capture(
    request: SourceCapturePreparationInput, *, limits: DecodeLimits, finalizer: SourceCaptureFinalizer,
    observation: SourceCaptureObservation, objects_current: ObjectObservations,
    collections_current: CollectionObservations,
) -> SourceCapturePreparation | SourceFailure:
    """Internal materialization for source.capture/1 and source.collection/1."""
    try:
        request = SourceCapturePreparationInput.model_validate(request, strict=True)
    except ValidationError as exc:
        fields = ValidatorAggregationHelper((SourceFieldIssue,))
        for error in exc.errors(include_input=False):
            loc = error["loc"]
            path = CheckedPath.from_pydantic_loc(SourceCapturePreparationInput, loc)
            while path is None and len(loc) > 1:
                loc = loc[:-1]
                path = CheckedPath.from_pydantic_loc(SourceCapturePreparationInput, loc)
            if path is None:
                # A root error has no containing request field (§11.3).
                raise
            message = error["msg"]
            if error["type"] == "extra_forbidden":
                message = f"{message} ({error['loc'][-1]})"
            fields.add(SourceFieldIssue(code=SourceFieldCode.INVALID_SHAPE, path=path, message=message))
        return SourceFailure(operation=SourceOperation.FINALIZE_CAPTURE, field_issues=fields.snapshot(), logic_issues=())

    witness = request.witness
    root = witness.capture_body
    bodies = {value.ref: value.payload for value in request.data.values}
    errors = ValidatorAggregationHelper((SourceLogicIssue,))
    if request.data.request.lease.world_uid != witness.world_uid:
        errors.add(issue(SourceLogicCode.WRONG_WORLD, root))
    if root not in bodies:
        errors.add(_gap(root))
        return _failure(errors.snapshot())
    try:
        capture = decode_body(bodies[root], SourceCapture, limits)
    except CanonicalEncodingError:
        errors.add(issue(SourceLogicCode.CORRUPT_BODY, root))
        return _failure(errors.snapshot())

    if capture.world_uid != witness.world_uid:
        errors.add(issue(SourceLogicCode.WRONG_WORLD, root))
    # The first G0 format has no registered object decoders or implicit leaves.
    for item in capture.objects:
        errors.add(issue(SourceLogicCode.UNSUPPORTED_FORMAT, item.body))
    decoded: dict[ArtifactRef, SourceCollectionBody] = {}
    mappings: list[tuple[SourceCollectionVersion, SourceCollectionBody]] = []
    for mapping in capture.collections:
        ref = mapping.body
        if ref.kind is not ArtifactKind.BLOB or ref.format_key != COLLECTION or ref.format_version != 1:
            errors.add(issue(SourceLogicCode.UNSUPPORTED_FORMAT, ref))
        elif ref in bodies:
            try:
                if ref not in decoded:
                    decoded[ref] = decode_body(bodies[ref], SourceCollectionBody, limits)
                mappings.append((mapping, decoded[ref]))
            except CanonicalEncodingError:
                errors.add(issue(SourceLogicCode.CORRUPT_BODY, ref))
    if errors.snapshot():
        for collection in capture.collections:
            if collection.body not in bodies:
                errors.add(_gap(collection.body))

    graph: DependencyGraph = (
        (root, tuple(mapping.body for mapping in capture.collections)),
        *((ref, ()) for ref in decoded),
    )
    return finalizer.finalize(
        witness, capture=capture, collections=tuple(mappings), dependencies=graph, admitted_refs=tuple(bodies),
        observation=observation, objects_current=objects_current, collections_current=collections_current,
        materialization_issues=errors.snapshot())
