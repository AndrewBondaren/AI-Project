"""Internal attempt carriers shared with the transaction owner."""
from pydantic import BaseModel
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyRelationIssue
from app.dataModel.patch.results.sectionResult import SectionRefused
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.dataModel.worldSnapshot.results.publication import CasConflictTrace


class _ApplyRefused[D: BaseModel](Exception):
    """Propagate a domain refusal across the outer rollback boundary."""

    def __init__(self, refusal: SectionRefused[D]) -> None:
        super().__init__(refusal.diagnostics)
        self.refusal = refusal


class SnapshotCasConflict(Exception):
    """Escapes the enclosing publication transaction to its caller after rollback."""

    category = SnapshotApplyOutcomeKind.CONFLICT

    def __init__(self, trace: CasConflictTrace) -> None:
        super().__init__("snapshot publication conflict")
        self.trace = trace


class _SnapshotValidationRefused[D: BaseModel](Exception):
    """Carry checked validation diagnostics through the caller's rollback boundary."""

    def __init__(self, category: SnapshotApplyOutcomeKind,
                 diagnostics: tuple[SnapshotApplyRelationIssue | D, ...]) -> None:
        self.category = category
        self.diagnostics = diagnostics
        super().__init__(diagnostics)


