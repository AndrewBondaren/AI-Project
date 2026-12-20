"""Capture preparation values crossing the G0 CALL and RETURN boundaries."""

from typing import Self

from pydantic import Field, model_validator

from app.dataModel.artifacts.read.groupRead import ArtifactGroupReadOutput
from app.dataModel.artifacts.references import ArtifactRef
from app.dataModel.engine.dag.errors.nodeError import NodeError
from app.dataModel.sourceVersioning._value import SourceValue
from app.dataModel.sourceVersioning.sourceCapture import SourceCapture
from app.dataModel.sourceVersioning.sourceCaptureRef import SourceCaptureRef
from app.dataModel.sourceVersioning.sourceCaptureWitness import SourceCaptureWitness
from app.dataModel.sourceVersioning.sourceErrors import SourceFailure, SourceLogicCode, SourceOperation


class SourceCapturePreparationInput(SourceValue, frozen=True):
    witness: SourceCaptureWitness
    data: ArtifactGroupReadOutput


class SourceCapturePreparation(SourceValue, frozen=True):
    witness: SourceCaptureWitness
    witness_ref: ArtifactRef
    capture: SourceCapture
    body_refs: tuple[ArtifactRef, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_shape(self) -> Self:
        SourceCaptureRef(world_uid=self.witness.world_uid, artifact=self.witness_ref)
        bodies = set(self.body_refs)
        if self.capture.world_uid != self.witness.world_uid:
            raise ValueError("capture and witness worlds differ")
        if len(bodies) != len(self.body_refs) or self.witness_ref in bodies or self.witness.capture_body not in bodies:
            raise ValueError("invalid candidate body set")
        if any(item.body not in bodies for item in (*self.capture.objects, *self.capture.collections)):
            raise ValueError("missing mapped body")
        return self


class SourceCaptureNodeError(NodeError):
    error: SourceFailure

    @model_validator(mode="after")
    def capture_operation(self) -> Self:
        if self.error.operation is not SourceOperation.FINALIZE_CAPTURE:
            raise ValueError("expected FINALIZE_CAPTURE failure")
        for issue in self.error.logic_issues:
            if issue.group_index is not None or issue.use_index is not None:
                raise ValueError("capture failures have no proof positions")
            if issue.code in (SourceLogicCode.MATERIALIZED_INPUT_INCOMPLETE, SourceLogicCode.CLOSURE_MISMATCH):
                if issue.artifact is None or issue.source is not None:
                    raise ValueError("expected only the missing or excess artifact ref")
        return self
