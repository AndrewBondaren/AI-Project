"""G0 preflight. No trusted issuer for §10.1 is bound in this slice."""

from pydantic import ValidationError

from app.application.artifacts.registry.artifactRegistry import ArtifactFormatRegistryBinding
from app.application.artifacts.staging.stageErrors import ArtifactInputRejected
from app.application.jsonValidation.resolution.diagnostics import ResolveContext
from app.application.jsonValidation.resolution.wireIssues import pydantic_issues
from app.dataModel.artifacts.read.groupRead import (
    ArtifactGroupReadInput, ArtifactGroupReadLimits, ArtifactGroupReadOutput, conflicting_indices,
)
from app.dataModel.artifacts.read.readErrors import (
    ArtifactGroupReadRefusal, ArtifactReadByteBudgetExceeded, ArtifactReadObjectBudgetExceeded,
    ArtifactReadRowBudgetExceeded, ArtifactReadUnavailable, GroupReason,
)
from app.dataModel.artifacts.references import ArtifactKind, ArtifactRef
from app.dataModel.artifacts.staging.inputErrors import ArtifactInputError, ArtifactInputIssue, ArtifactInputIssueCode
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.fields.fieldBinding import bind_field
from app.dataModel.fields.fieldRef import FieldRef
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.validation.importIssues.jsonFieldError import JsonFieldError
from app.dataModel.validation.importIssues.wireShapeIssue import WireShapeIssue


class ArtifactReadRejected(Exception):
    def __init__(self, refusal: ArtifactGroupReadRefusal) -> None:
        self.refusal = ArtifactGroupReadRefusal.model_validate(refusal, strict=True)
        super().__init__("artifact group read rejected")


_BODY_REFS: FieldRef[ArtifactGroupReadInput, tuple[ArtifactRef, ...]] = FieldRef(
    lambda: ArtifactGroupReadInput, lambda value: value.body_refs)


def _valid_slots(request: ArtifactGroupReadInput) -> tuple[ArtifactRef | None, ...]:
    """Keep original positions when another field or one of the refs failed."""
    if not isinstance(request, ArtifactGroupReadInput) or bind_field(_BODY_REFS).field not in vars(request):
        return ()
    refs = _BODY_REFS.select(request)
    if type(refs) is not tuple:
        return ()
    slots: list[ArtifactRef | None] = []
    for ref in refs:
        try:
            slots.append(ArtifactRef.model_validate(ref, strict=True))
        except ValidationError:
            slots.append(None)
    return tuple(slots)


def _validate(request: ArtifactGroupReadInput) -> ArtifactGroupReadInput:
    issues = ValidatorAggregationHelper[JsonFieldError | WireShapeIssue | ArtifactInputIssue](
        (JsonFieldError, WireShapeIssue, ArtifactInputIssue))
    refs: tuple[ArtifactRef | None, ...]
    try:
        request = ArtifactGroupReadInput.model_validate(request, strict=True)
        refs = _BODY_REFS.select(request)
    except ValidationError as exc:
        context = ResolveContext(collect_only=True)
        for issue in pydantic_issues(context, ArtifactGroupReadInput, exc, raw=request):
            if not isinstance(issue, (JsonFieldError, WireShapeIssue)):
                raise RuntimeError("unexpected structural issue") from exc
            issues.add(issue)
        refs = _valid_slots(request)

    for first, index in conflicting_indices(refs):
        issues.add(ArtifactInputIssue(code=ArtifactInputIssueCode.DESCRIPTOR_MISMATCH,
            path=CheckedPath.root(ArtifactGroupReadInput).field(_BODY_REFS).item(index).freeze(),
            message=f"artifact descriptors at indices {first} and {index} disagree"))
    issues.raise_if_any(lambda items: ArtifactInputRejected(ArtifactInputError(issues=items)))
    return request


class ArtifactGroupRead:
    def __init__(self, registry: ArtifactFormatRegistryBinding, trusted: ArtifactGroupReadLimits) -> None:
        self._registry = registry
        self._trusted = ArtifactGroupReadLimits.model_validate(trusted, strict=True)

    async def read_verified(self, request: ArtifactGroupReadInput) -> ArtifactGroupReadOutput:
        request = _validate(request)
        refs = request.unique_refs()
        limits, trusted = request.limits, self._trusted
        errors = ValidatorAggregationHelper[GroupReason]((
            ArtifactReadUnavailable, ArtifactReadByteBudgetExceeded,
            ArtifactReadRowBudgetExceeded, ArtifactReadObjectBudgetExceeded,
        ))
        max_bytes = min(limits.max_bytes_per_ref, trusted.max_bytes_per_ref)
        max_rows = min(limits.max_rows_per_ref, trusted.max_rows_per_ref)
        total_bytes = total_rows = 0
        for ref in refs:
            try:
                self._registry.validate(ref)
                supported = ref.kind is ArtifactKind.BLOB
            except ValueError:
                supported = False
            if not supported:
                errors.add(ArtifactReadUnavailable(reason="UNSUPPORTED_FORMAT", ref=ref))
            if ref.nbytes > max_bytes:
                errors.add(ArtifactReadByteBudgetExceeded(ref=ref, actual_bytes=ref.nbytes, limit_bytes=max_bytes))
            if ref.row_count is not None and ref.row_count > max_rows:
                errors.add(ArtifactReadRowBudgetExceeded(ref=ref, actual_rows=ref.row_count, limit_rows=max_rows))
            total_bytes += ref.nbytes
            total_rows += ref.row_count or 0

        objects = min(limits.max_objects, trusted.max_objects)
        byte_limit = min(limits.max_total_bytes, trusted.max_total_bytes)
        row_limit = min(limits.max_total_rows, trusted.max_total_rows)
        if len(refs) > objects:
            errors.add(ArtifactReadObjectBudgetExceeded(actual_objects=len(refs), limit_objects=objects))
        if total_bytes > byte_limit:
            errors.add(ArtifactReadByteBudgetExceeded(ref=None, actual_bytes=total_bytes, limit_bytes=byte_limit))
        if total_rows > row_limit:
            errors.add(ArtifactReadRowBudgetExceeded(ref=None, actual_rows=total_rows, limit_rows=row_limit))

        # A lease or a restored request cannot attest to the origin of this call.
        reasons = errors.snapshot() or (ArtifactReadUnavailable(reason="NOT_AUTHORIZED", ref=None),)
        raise ArtifactReadRejected(ArtifactGroupReadRefusal(request=request, reasons=reasons))
