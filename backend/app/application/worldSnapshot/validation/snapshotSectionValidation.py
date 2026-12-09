"""Validate sections and aggregate their ordered refusals."""
from pydantic import BaseModel
from app.application.patch.errors import SectionHandlerContractError
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.worldSnapshot.contracts.commitScope import CommitReadScope
from app.application.worldSnapshot.service.attemptContextBuilder import SnapshotAttemptContextBuilder
from app.application.worldSnapshot.validation.preparedDependencyValidator import SnapshotPreparedDependencyValidator
from app.dataModel.patch.request.patchSet import PatchSet
from app.dataModel.patch.sections.dependency import SectionDependency
from app.application.worldSnapshot.contracts.context import SnapshotValidationContext
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.worldSnapshot.results.applyIssues import SnapshotApplyRelationIssue
from app.dataModel.patch.results.sectionResult import SectionRefused
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.worldSnapshot.results.outcomeKind import SnapshotApplyOutcomeKind
from app.application.worldSnapshot.service.snapshotAttemptErrors import _SnapshotValidationRefused
from app.dataModel.worldSnapshot.reads.sectionSource import SectionSourceBinding


class SnapshotSectionValidation[D: BaseModel]:
    def __init__(self, registry: SectionRegistry[D], contexts: SnapshotAttemptContextBuilder[D],
                 dependencies: SnapshotPreparedDependencyValidator) -> None:
        self._registry, self._contexts, self._dependencies = registry, contexts, dependencies

    async def validate[S: DomainSection](self, request: PatchSet[S], *, scope: CommitReadScope,
                                 resolved_dependencies: tuple[SectionDependency, ...],
                                 section_sources: tuple[SectionSourceBinding, ...] = ()
                                 ) -> SnapshotValidationContext[S]:
        """New-attempt phase, after claim/replay and expected/source binding checks."""
        scope.assert_active()
        dependency_issues = self._dependencies.validate(request)
        if dependency_issues:
            # Snapshot-owned diagnostics are not domain SectionRefused diagnostics.
            raise _SnapshotValidationRefused(SnapshotApplyOutcomeKind.REJECTED, dependency_issues)
        validation = self._contexts.build(request, scope=scope, resolved_dependencies=resolved_dependencies,
                                          section_sources=section_sources)
        diagnostics = ValidatorAggregationHelper((SnapshotApplyRelationIssue, *self._registry.diagnostic_types))
        # The runtime class roster is BaseModel; checked handler outputs retain D.
        checked_diagnostics: list[D] = []
        categories = []
        for section in request.sections:
            self._contexts.assert_bound(validation, request=request, scope=scope)
            try:
                outcome = await self._registry.resolve(section).validate(section, validation)
            except SectionHandlerContractError as error:
                raise PublicationInfrastructureError("invalid handler validation output") from error
            if isinstance(outcome, SectionRefused):
                for issue in outcome.diagnostics:
                    diagnostics.add(issue)
                    checked_diagnostics.append(issue)
                categories.append(outcome.category)
        if categories:
            category = (SnapshotApplyOutcomeKind.REJECTED if SnapshotApplyOutcomeKind.REJECTED in categories
                        else SnapshotApplyOutcomeKind.CONFLICT)
            raise _SnapshotValidationRefused[D](category, tuple(checked_diagnostics))
        return validation
