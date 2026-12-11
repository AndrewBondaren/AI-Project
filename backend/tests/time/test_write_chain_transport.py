"""Transport failures remain distinct from business outputs through real CALL."""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from app.application.engine.nodes.snapshot.applyTimeSnapshotNode import ApplyTimeSnapshotNode
from app.application.engine.nodes.time.prepareTimeAdvanceNode import PrepareTimeAdvanceNode
from app.application.engine.nodes.time.writeTimeChangesNode import WriteTimeChangesNode, PREPARE_KEY, PREPARE_TARGET, ASSEMBLE_TARGET
from app.application.engine.contracts.invocation.resumeEvent import CallResults, ReturnedCall, CallSuccess
from app.application.engine.runtime.execution.pythonNodeError import PythonNodeError
from app.application.publication.errors import UnknownCommitOutcome, OperationBusyError, PublicationInfrastructureError
from app.application.worldSnapshot.errors import SnapshotPublicError, SnapshotOperationCancelledError
from app.composition.snapshotTime.nodeContracts import TimeWriteChangesState
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled, OperationCancellationReason
from app.dataModel.engine.nodes.snapshot.errors import SnapshotPublicNodeError, SnapshotOperationCancelledNodeError
from app.dataModel.worldSnapshot.errors.publicFault import SnapshotPublicFault, SnapshotPublicOperation, SnapshotPublicFailureKind
from tests.time.test_write_chain import write_request, run_chain, refused_apply
from tests.time.test_public_apply import batch


class WriteChainTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_raw_failures_and_public_carriers(self):
        fault = SnapshotPublicFault(operation=SnapshotPublicOperation.APPLY, kind=SnapshotPublicFailureKind.BUSY,
            operation_id="op", request_fingerprint="a" * 64, input_issues=())
        cancelled = OperationCancelled(operation_id="op", reason=OperationCancellationReason.REQUESTED)
        cases = ((UnknownCommitOutcome("unknown"), None), (OperationBusyError("busy"), None),
            (PublicationInfrastructureError("infra"), None), (asyncio.CancelledError(), None),
            (SnapshotPublicError(fault), SnapshotPublicNodeError),
            (SnapshotOperationCancelledError(cancelled), SnapshotOperationCancelledNodeError))
        for error, carrier in cases:
            with self.subTest(error=type(error)):
                snapshot = SimpleNamespace(apply=AsyncMock(side_effect=error))
                value = write_request()
                # The leaf itself preserves raw exception identity; Engine owns runtime transport.
                with self.assertRaises(PythonNodeError if carrier else type(error)) as caught:
                    await ApplyTimeSnapshotNode(snapshot=snapshot).execute(batch(value.request.base.publication))
                if carrier is None:
                    self.assertIs(caught.exception, error)
                _, graph = await run_chain(value, snapshot)
                root = graph.records[graph.root]
                self.assertEqual(root.status, "CANCELLED" if isinstance(error, asyncio.CancelledError) else "FAILED")
                child = next(r for r in graph.records.values() if r.node_id == ApplyTimeSnapshotNode.id)
                self.assertEqual(child.status, root.status)
                if carrier is None:
                    self.assertIsNone(root.terminal)
                else:
                    restored = carrier.model_validate_json(root.terminal_payload())
                    self.assertEqual(restored.fault if isinstance(restored, SnapshotPublicNodeError) else restored.outcome,
                        fault if carrier is SnapshotPublicNodeError else cancelled)

    async def test_preparation_failure_never_calls_downstream(self):
        for error in (RuntimeError("prepare failed"), asyncio.CancelledError()):
            with self.subTest(error=type(error)):
                assembly, apply = Mock(), AsyncMock()
                with patch.object(PrepareTimeAdvanceNode, "execute", side_effect=error):
                    _, graph = await run_chain(write_request(), SimpleNamespace(apply=apply), SimpleNamespace(assemble=assembly))
                assembly.assert_not_called()
                apply.assert_not_called()
                self.assertEqual(graph.records[graph.root].status,
                    "CANCELLED" if isinstance(error, asyncio.CancelledError) else "FAILED")

    async def test_wrong_resume_target_and_result(self):
        parent = WriteTimeChangesNode()
        state = TimeWriteChangesState(stage="prepare", request=write_request())
        for event in (CallResults(()), CallResults((ReturnedCall(PREPARE_KEY, ASSEMBLE_TARGET, CallSuccess(refused_apply())),)),
                      CallResults((ReturnedCall(PREPARE_KEY, PREPARE_TARGET, CallSuccess(refused_apply())),))):
            with self.assertRaises((KeyError, TypeError)):
                await parent.resume(state, event)
