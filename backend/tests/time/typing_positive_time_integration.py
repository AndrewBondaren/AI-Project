from typing import assert_type
from app.application.engine.nodes.patchSet.assembleTimePatchSetNode import AssembleTimePatchSetNode
from app.application.engine.nodes.snapshot.applyTimeSnapshotNode import ApplyTimeSnapshotNode
from app.application.engine.nodes.time.writeTimeChangesNode import WriteTimeChangesNode
from app.application.patch.assembly.patchSetAssembler import PatchSetAssembler
from app.composition.snapshotTime.contracts import TimePatchSetAssemblyInput, TimePatchSet, TimeSnapshotApplyResult
from app.composition.snapshotTime.nodeContracts import TimeWriteChangesInput, TimeWriteChangesOutput, TimeWriteChangesState, TimeAssemblePatchSetOutput
from app.dataModel.patch.results.assembly import PatchSetAssemblyRefused
from app.application.engine.nodes.time.prepareTimeAdvanceNode import PrepareTimeAdvanceNode
from app.application.engine.nodes.time.prepareTimeChangesNode import PrepareTimeChangesNode
from app.application.engine.contracts.invocation.nodeStep import NodeStep
from app.dataModel.engine.nodes.time.advanceCaller import PrepareTimeAdvanceOutput, PrepareTimeChangesOutput, TimeAdvanceCallerState
from app.dataModel.time.changes.advance import PrepareAdvance
from app.application.time.storage.statePort import ITimeAcceptedStateReader, ITimeCommitBinding, IBoundTimeStateWriter
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope, CommitScope
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.storage.append import TimeAppendConflict, TimeStateAppend, TimeStateAppended
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.application.time.storage.commitBinding import TimeCommitBinding
from app.application.time.storage.statePort import ITimeStateStore
from app.db.repositories.sqlite.time.stateStore import SqliteTimeStateStore
from app.db.models.time.historyRows import TimeSnapshotHistoryRow
from app.dataModel.identity.uid import EntityUid
from app.dataModel.patch.values import FormatVersion
from app.dataModel.validation.diagnostics.runtimeIssueContext import RevisionHex


async def read_clock(reader: ITimeAcceptedStateReader, request: TimeAcceptedStateRead, scope: CommitReadScope) -> None:
    assert_type(await reader.read(request, scope), TimeCapture)


async def append_clock(binding: ITimeCommitBinding, request: TimeStateAppend, scope: CommitScope) -> None:
    writer = binding.bind(scope)
    assert_type(writer, IBoundTimeStateWriter)
    assert_type(await writer.append(request), TimeStateAppended | TimeAppendConflict)


def concrete_binding(reader: ITimeAcceptedStateReader, store: SqliteTimeStateStore) -> ITimeCommitBinding:
    port: ITimeStateStore = store
    return TimeCommitBinding(reader, port)


def history_row_types(row: TimeSnapshotHistoryRow) -> None:
    assert_type(row.snapshot_id, EntityUid)
    assert_type(row.world_uid, EntityUid)
    assert_type(row.operation_id, EntityUid)
    assert_type(row.format_version, FormatVersion)
    assert_type(row.payload, bytes)
    assert_type(row.checksum, RevisionHex)


async def caller_types(leaf: PrepareTimeAdvanceNode, parent: PrepareTimeChangesNode, request: PrepareAdvance) -> None:
    assert_type(await leaf.execute(request), PrepareTimeAdvanceOutput)
    assert_type(await parent.start(request), NodeStep[PrepareTimeChangesOutput, TimeAdvanceCallerState])


async def downstream_types(assembly: AssembleTimePatchSetNode, apply: ApplyTimeSnapshotNode,
                           parent: WriteTimeChangesNode, request: TimeWriteChangesInput, patch_set: TimePatchSet) -> None:
    assert_type(PatchSetAssembler(TimePatchSetAssemblyInput, TimePatchSet).assemble(request.assembly_input),
                TimePatchSet | PatchSetAssemblyRefused)
    assert_type(await assembly.execute(request.assembly_input), TimeAssemblePatchSetOutput)
    assert_type(await apply.execute(patch_set), TimeSnapshotApplyResult)
    assert_type(await parent.start(request), NodeStep[TimeWriteChangesOutput, TimeWriteChangesState])
