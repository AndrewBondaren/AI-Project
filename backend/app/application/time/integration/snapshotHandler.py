"""Time transaction participant; Snapshot owns ordering and publication."""

from app.dataModel.patch.sections.section import DomainSection
from app.application.patch.contracts.sectionHandler import DomainSectionHandler, SectionContract
from app.application.publication.errors import PublicationInfrastructureError
from app.application.time.integration.errors import TimeCommitInfrastructureError
from app.application.time.integration.refusalValidator import TimeRefusalValidator
from app.application.time.storage.statePort import ITimeAcceptedStateReader, ITimeCommitBinding
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext, SnapshotValidationContext
from app.dataModel.patch.results.sectionResult import SectionAccepted, SectionApplyReceipt
from app.dataModel.time.changes.section import PrepareTimeAdvanceSection, TimeAdvanceSection, TIME_ADVANCE_SECTION_FORMAT
from app.dataModel.time.results.commit import TimeCommitFault, TimeCommitFaultCode, TimeCommitIssueCode as Code, TimeCommitRelationIssue
from app.dataModel.time.results.refusal import TimeSectionRefused
from app.dataModel.time.storage.append import TimeAppendConflict, TimeStateAppend, TimeStateAppended, TIME_ADVANCE_HISTORY_FORMAT
from app.dataModel.time.storage.read import TimeAcceptedStateRead
from app.dataModel.time.storage.state import CLOCK_FORMAT, CLOCK_SECTION
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceBinding, SnapshotSectionSource
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind as Outcome
from app.dataModel.worldSnapshot.sections.refs import SectionHistoryRef, SectionStateRef
from app.dataModel.worldSnapshot.sections.retention import SectionHistoryRetention, SectionStateRetention


class TimeSectionHandler(DomainSectionHandler[TimeAdvanceSection, TimeCommitRelationIssue]):
    def __init__(self, contract: SectionContract[TimeAdvanceSection], reader: ITimeAcceptedStateReader,
                 binding: ITimeCommitBinding, refusals: TimeRefusalValidator) -> None:
        if (contract.section_model is not TimeAdvanceSection or contract.key != CLOCK_SECTION
                or contract.supported_versions != frozenset({TIME_ADVANCE_SECTION_FORMAT})):
            raise ValueError("Time handler requires its native section contract")
        self._contract, self._reader, self._binding, self._refusals = contract, reader, binding, refusals

    @property
    def contract(self) -> SectionContract[TimeAdvanceSection]:
        return self._contract

    @property
    def refusal_model(self) -> type[TimeSectionRefused]:
        return TimeSectionRefused

    @staticmethod
    def _source[AttemptSection: DomainSection](context: SnapshotValidationContext[AttemptSection]) -> SectionSourceBinding:
        sources = tuple(source for source in context.section_sources
            if (source.state_ref.section_key if isinstance(source, SnapshotSectionSource) else source.section_key) == CLOCK_SECTION)
        if len(sources) != 1:
            raise PublicationInfrastructureError("Time requires exactly one Snapshot source binding")
        return sources[0]

    @staticmethod
    def _request[AttemptSection: DomainSection](section: TimeAdvanceSection, context: SnapshotValidationContext[AttemptSection]) -> PrepareTimeAdvanceSection:
        if type(section) is not TimeAdvanceSection:
            raise TypeError("expected concrete TimeAdvanceSection")
        TimeAdvanceSection.model_validate(section, strict=True)
        return PrepareTimeAdvanceSection(proposal=section.patches[0].proposal,
            operation_id=context.operation_id, expected_world=context.expected_world)

    def _refusal(self, request: PrepareTimeAdvanceSection,
                 issues: tuple[TimeCommitRelationIssue, ...]) -> TimeSectionRefused:
        category = Outcome.REJECTED if any(issue.code is Code.OPERATION_MISMATCH for issue in issues) else Outcome.CONFLICT
        result = TimeSectionRefused(category=category, diagnostics=issues)
        self._refusals.validate(result, request)
        return result

    async def validate[AttemptSection: DomainSection](self, section: TimeAdvanceSection,
                       context: SnapshotValidationContext[AttemptSection]) -> SectionAccepted | TimeSectionRefused:
        context.read_scope.assert_active()
        request = self._request(section, context)
        proposal = request.proposal
        errors = ValidatorAggregationHelper((TimeCommitRelationIssue,))
        if proposal.operation_id != request.operation_id:
            errors.add(TimeCommitRelationIssue(code=Code.OPERATION_MISMATCH, request=request, observed=None))
        publication_matches = proposal.base.publication == request.expected_world
        timeline_matches = proposal.base.point.timeline_id == request.expected_world.active_timeline_id
        if not publication_matches:
            errors.add(TimeCommitRelationIssue(code=Code.PUBLICATION_MISMATCH, request=request, observed=None))
        if not timeline_matches:
            errors.add(TimeCommitRelationIssue(code=Code.TIMELINE_MISMATCH, request=request, observed=None))
        if publication_matches and timeline_matches:
            observed = await self._reader.read(TimeAcceptedStateRead(publication=request.expected_world,
                source=self._source(context)), context.read_scope)
            if observed.publication != request.expected_world:
                raise PublicationInfrastructureError("Time reader returned another query publication")
            if observed.point != proposal.base.point:
                errors.add(TimeCommitRelationIssue(code=Code.STATE_MISMATCH, request=request, observed=observed.point))
        issues = errors.snapshot()
        return self._refusal(request, issues) if issues else SectionAccepted()

    async def apply[AttemptSection: DomainSection](self, section: TimeAdvanceSection,
                    context: SnapshotApplyContext[AttemptSection]) -> SectionApplyReceipt | TimeSectionRefused:
        context.scope.assert_active()
        validation = await self.validate(section, context.validation)
        if isinstance(validation, TimeSectionRefused):
            return validation
        request = self._request(section, context.validation)
        append = TimeStateAppend(operation_id=request.operation_id, snapshot=context.world_snapshot,
            patch=section.patches[0], next_publication=context.next_publication, source=self._source(context.validation))
        result = await self._binding.bind(context.scope).append(append)
        if type(result) is TimeAppendConflict:
            TimeAppendConflict.model_validate(result, strict=True)
            if result.expected != request.proposal.base.point:
                raise PublicationInfrastructureError("Time writer conflict addresses another expected point")
            return self._refusal(request, (TimeCommitRelationIssue(code=Code.STATE_MISMATCH,
                request=request, observed=result.observed),))
        if type(result) is not TimeStateAppended:
            raise PublicationInfrastructureError("Time writer returned an unsupported acknowledgement")
        TimeStateAppended.model_validate(result, strict=True)
        expected_state = SectionStateRef(snapshot=context.world_snapshot, section_key=CLOCK_SECTION, format_version=CLOCK_FORMAT)
        expected_history = SectionHistoryRef(snapshot=context.world_snapshot, section_key=CLOCK_SECTION,
            format_version=TIME_ADVANCE_HISTORY_FORMAT)
        if result.state_ref != expected_state or result.history_ref != expected_history:
            raise TimeCommitInfrastructureError((TimeCommitFault(code=TimeCommitFaultCode.APPEND_PROVENANCE_MISMATCH,
                publication=request.expected_world, state_ref=expected_state, target=context.world_snapshot),))
        return SectionApplyReceipt(section_key=CLOCK_SECTION,
            states=(SectionStateRetention(state=result.state_ref, artifacts=()),),
            history=(SectionHistoryRetention(history=result.history_ref, artifacts=()),),
            changed=(section.patches[0].header.ref,))
