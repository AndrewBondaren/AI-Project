"""Closed Time Snapshot result; not an Engine-wide diagnostic union."""

from app.dataModel.time.results.commit import TimeCommitRelationIssue
from app.dataModel.time.changes.section import TimeAdvanceSection
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.request.assembly import PatchSetAssemblyInput
from app.dataModel.worldSnapshot.results.apply import SnapshotApplyResult


class TimeSnapshotApplyResult(SnapshotApplyResult[TimeCommitRelationIssue]):
    pass


class TimePatchSet(PatchSet[TimeAdvanceSection]):
    pass


class TimePatchSetAssemblyInput(PatchSetAssemblyInput[TimeAdvanceSection]):
    pass
