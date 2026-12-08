"""Check only the local Time specialization of an existing publication binding."""

from dataclasses import dataclass
from typing import get_args

from app.application.publication.contracts.resultBinding import PublicationResultBinding
from app.composition.snapshotTime.contracts import TimeSnapshotApplyResult
from app.dataModel.time.results.commit import TimeCommitRelationIssue
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyRelationIssue


@dataclass(frozen=True)
class TimeSnapshotBinding:
    publication_binding: PublicationResultBinding[TimeSnapshotApplyResult]

    def __post_init__(self) -> None:
        binding = self.publication_binding
        if not isinstance(binding, PublicationResultBinding) or binding.result_model is not TimeSnapshotApplyResult:
            raise TypeError("Time composition requires its exact Snapshot result")
        roots = tuple(entry.type_id for entry in binding.manifest.entries
            if entry.python_type is TimeSnapshotApplyResult)
        if binding.snapshot_format_version != 1 or roots != (20150,):
            raise ValueError("Time Snapshot requires current pair (1, 20150)")
        diagnostic = get_args(binding.result_model.model_fields["diagnostics"].annotation)[0]
        if set(get_args(diagnostic)) != {TimeCommitRelationIssue, SnapshotApplyRelationIssue}:
            raise ValueError("Time Snapshot diagnostic roster differs from its concrete result")


def build_time_snapshot_binding(*,
        publication_binding: PublicationResultBinding[TimeSnapshotApplyResult]) -> TimeSnapshotBinding:
    return TimeSnapshotBinding(publication_binding=publication_binding)
