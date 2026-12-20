"""Pure checks of Source-owned observations supplied for one candidate."""

from dataclasses import dataclass
from enum import StrEnum

from pydantic import ValidationError

from app.application.worldData.sourceVersioning.capture.formats import witness_ref
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.identity.uid import EntityUid
from app.dataModel.sourceVersioning.sourceBodyVersion import SourceBodyVersion, SourceCollectionVersion
from app.dataModel.sourceVersioning.sourceCapture import SourceCapture
from app.dataModel.sourceVersioning.sourceCaptureRef import SourceCaptureRef
from app.dataModel.sourceVersioning.sourceCaptureWitness import SourceCaptureWitness
from app.dataModel.sourceVersioning.sourceErrors import SourceLogicCode, SourceLogicIssue
from app.dataModel.sourceVersioning.sourceVersionRef import SourceCollectionVersionRef, SourceVersionRef
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


type ObjectObservations = tuple[tuple[SourceVersionRef, SourceBodyVersion | None], ...]
type CollectionObservations = tuple[tuple[SourceCollectionVersionRef, SourceCollectionVersion | None], ...]


class SourceCaptureState(StrEnum):
    ABSENT = "absent"
    STAGED_ONLY = "staged_only"
    PRESENT = "present"
    CONTENT_REMOVED = "content_removed"


@dataclass(frozen=True, slots=True)
class SourceCaptureObservation:
    capture_uid: EntityUid
    state: SourceCaptureState
    identity: SourceCaptureRef | None
    content: SourceCaptureWitness | None

    def __post_init__(self) -> None:
        if type(self.state) is not SourceCaptureState:
            raise TypeError("expected Source capture state")
        has_identity = self.state in (SourceCaptureState.PRESENT, SourceCaptureState.CONTENT_REMOVED)
        has_content = self.state in (SourceCaptureState.PRESENT, SourceCaptureState.STAGED_ONLY)
        if has_identity != (self.identity is not None) or has_content != (self.content is not None):
            raise ValueError("inconsistent capture observation")
        if self.identity is not None:
            if type(self.identity) is not SourceCaptureRef:
                raise TypeError("expected Source capture identity")
            SourceCaptureRef.model_validate(self.identity, strict=True)
        if self.content is not None:
            if type(self.content) is not SourceCaptureWitness:
                raise TypeError("expected Source capture witness")
            SourceCaptureWitness.model_validate(self.content, strict=True)
            if self.content.capture_uid != self.capture_uid:
                raise ValueError("observed another capture uid")
            if self.identity is not None and (
                self.identity.world_uid != self.content.world_uid or self.identity.artifact != witness_ref(self.content)
            ):
                raise ValueError("observed identity does not match its content")


def issue(code: SourceLogicCode, artifact: ArtifactRef | None = None,
          source: SourceVersionRef | SourceCollectionVersionRef | None = None) -> SourceLogicIssue:
    return SourceLogicIssue(code=code, artifact=artifact, source=source, group_index=None, use_index=None)


def check_capture_revisions(
    capture: SourceCapture, *, objects: ObjectObservations, collections: CollectionObservations,
) -> tuple[SourceLogicIssue, ...]:
    errors = ValidatorAggregationHelper((SourceLogicIssue,))
    if type(objects) is not tuple or type(collections) is not tuple:
        raise TypeError("expected tuples of observations")
    capture = SourceCapture.model_validate(capture, strict=True)
    for mappings, observations in ((capture.objects, objects), (capture.collections, collections)):
        for expected, pair in zip(mappings, observations, strict=True):
            if type(pair) is not tuple:
                raise TypeError("expected an observation pair")
            requested, current = pair
            if type(requested) is not type(expected.source) or (
                current is not None and type(current) is not type(expected)
            ):
                raise TypeError("wrong revision observation type")
            try:
                requested = type(expected.source).model_validate(requested, strict=True)
                if current is not None:
                    current = type(expected).model_validate(current, strict=True)
            except ValidationError as exc:
                raise TypeError("invalid revision observation") from exc
            if requested != expected.source:
                raise ValueError("expected one observation per mapping in capture order")
            if current is not None:
                actual = current.source
                if isinstance(actual, SourceVersionRef) and isinstance(requested, SourceVersionRef):
                    same = actual.object_id == requested.object_id
                elif isinstance(actual, SourceCollectionVersionRef) and isinstance(requested, SourceCollectionVersionRef):
                    same = actual.collection_id == requested.collection_id
                else:
                    raise TypeError("wrong current source type")
                if not same:
                    raise ValueError("current mapping belongs to another identity")
            if current is None or current.source.revision != requested.revision:
                errors.add(issue(SourceLogicCode.REVISION_CONFLICT, source=requested))
            elif current.body != expected.body:
                errors.add(issue(SourceLogicCode.BODY_MAPPING_CONFLICT, expected.body, requested))
    return errors.snapshot()
