"""Validate the closed Snapshot composition before execution."""
from pydantic import BaseModel
from typing import get_args, get_origin, Union
from types import UnionType
from app.application.publication.contracts.resultBinding import PublicationResultBinding
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.patch.encoding.patchSetCodec import PatchSetCodec
from app.application.publication.contracts.operationStore import IOperationStore
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyRelationIssue
from app.dataModel.patch.sections.section import DomainSection


def validate_snapshot_composition[S: DomainSection, D: BaseModel, T: SnapshotApplyResult[BaseModel]](
    registry: SectionRegistry[D], request_codec: PatchSetCodec[S],
    publication_binding: PublicationResultBinding[T], operations: IOperationStore[T],
) -> None:
    if not isinstance(request_codec, PatchSetCodec) or request_codec.registry is not registry:
        raise ValueError("Snapshot and request codec must share the exact registry")
    if not isinstance(publication_binding, PublicationResultBinding):
        raise TypeError("expected PublicationResultBinding")
    if publication_binding is not operations.result_binding or operations.record_model is not publication_binding.record_model:
        raise ValueError("Snapshot and operation store must share the exact result binding and record model")
    annotation = publication_binding.result_model.model_fields["diagnostics"].annotation
    args = get_args(annotation)
    if get_origin(annotation) is not tuple or len(args) != 2 or args[1] is not Ellipsis:
        raise TypeError("result diagnostics require a closed tuple annotation")
    members = get_args(args[0]) if get_origin(args[0]) in (UnionType, Union) else (args[0],)
    if set(members) != {SnapshotApplyRelationIssue} | registry.diagnostic_types:
        raise ValueError("Snapshot result diagnostic roster differs from registry")
