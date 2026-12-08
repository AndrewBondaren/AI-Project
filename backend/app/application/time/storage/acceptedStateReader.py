"""Read required clock payload at the exact source chosen by Snapshot."""

from app.application.time.integration.errors import TimeCommitInfrastructureError, TimeStoredStateError
from app.application.time.storage.statePort import TimePayloads
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.dataModel.time.reads.capture import TimeCapture
from app.dataModel.time.results.commit import TimeCommitFault, TimeCommitFaultCode as Code
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.dataModel.time.storage.state import CLOCK_FORMAT, CLOCK_SECTION
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.worldSnapshot.reads.sectionSource import SnapshotSectionSource


class TimeAcceptedStateReader:
    def __init__(self, payloads: TimePayloads) -> None:
        self._payloads = payloads

    async def read(self, request: TimeAcceptedStateRead, scope: CommitReadScope) -> TimeCapture:
        request = TimeAcceptedStateRead.model_validate(request, strict=True)
        scope.assert_active()
        source, publication = request.source, request.publication
        ref = source.state_ref if isinstance(source, SnapshotSectionSource) else None
        errors = ValidatorAggregationHelper((TimeCommitFault,))

        def fault(code: Code) -> TimeCommitFault:
            return TimeCommitFault(code=code, publication=publication, state_ref=ref, target=None)

        key = source.state_ref.section_key if isinstance(source, SnapshotSectionSource) else source.section_key
        if source.query_publication != publication or key != CLOCK_SECTION:
            errors.add(fault(Code.SOURCE_BINDING_MISMATCH))
        if ref is not None and ref.format_version != CLOCK_FORMAT:
            errors.add(fault(Code.UNSUPPORTED_STATE_VERSION))
        errors.raise_if_any(TimeCommitInfrastructureError)
        try:
            if isinstance(source, SnapshotSectionSource):
                stored = await self._payloads.read_section(source.state_ref, scope)
                if stored is None:
                    raise TimeCommitInfrastructureError((fault(Code.REQUIRED_STATE_MISSING),))
                if stored.ref != source.state_ref:
                    raise TimeCommitInfrastructureError((fault(Code.SOURCE_BINDING_MISMATCH),))
                point = stored.state.point
            else:
                binding = await self._payloads.read_binding(source.source_publication, scope)
                if binding is None:
                    raise TimeCommitInfrastructureError((fault(Code.REQUIRED_STATE_MISSING),))
                if binding.publication != publication:
                    raise TimeCommitInfrastructureError((fault(Code.SOURCE_BINDING_MISMATCH),))
                point = binding.state.point
        except TimeStoredStateError as error:
            raise TimeCommitInfrastructureError((fault(error.code),)) from error
        scope.assert_active()
        if point.world_uid != publication.world_uid or point.timeline_id != publication.active_timeline_id:
            raise TimeCommitInfrastructureError((fault(Code.SOURCE_BINDING_MISMATCH),))
        return TimeCapture(publication=publication, point=point)
