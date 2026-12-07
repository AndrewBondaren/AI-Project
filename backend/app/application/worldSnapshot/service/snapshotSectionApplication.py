"""Apply one section and validate its receipt before the next section."""
from collections.abc import Mapping
from pydantic import BaseModel
from app.application.patch.errors import SectionHandlerContractError
from app.application.patch.registry.sectionRegistry import SectionRegistry
from app.application.worldSnapshot.validation.snapshotReceiptValidator import SnapshotReceiptValidator
from app.application.worldSnapshot.service.attemptContextBuilder import SnapshotAttemptContextBuilder
from app.dataModel.patch.request.patchSet import PatchSet
from app.application.worldSnapshot.contracts.context import SnapshotApplyContext
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.worldSnapshot.metadata.envelope import SnapshotEnvelope
from app.dataModel.patch.results.sectionResult import SectionApplyReceipt, SectionRefused
from app.dataModel.patch.sections.section import DomainSection
from app.dataModel.worldSnapshot.identity.refs import SnapshotRef
from app.application.worldSnapshot.service.snapshotAttemptErrors import _ApplyRefused


class SnapshotSectionApplication[D: BaseModel]:
    def __init__(self, registry: SectionRegistry[D], contexts: SnapshotAttemptContextBuilder[D],
                 receipts: SnapshotReceiptValidator) -> None:
        self._registry, self._contexts, self._receipts = registry, contexts, receipts

    async def apply[S: DomainSection](self, section: DomainSection, section_index: int,
                                      context: SnapshotApplyContext,
                                      bases: Mapping[SnapshotRef, SnapshotEnvelope],
                                      request: PatchSet[S]) -> SectionApplyReceipt:
        self._contexts.assert_bound(context.validation, request=request, scope=context.scope.read_scope)
        # SNAPSHOT-V1-BOUNDARY: deferred domains keep their v1 contracts.
        # This dispatch accepts registered native sections; it must not adapt
        # generator output or invoke a domain's public pipeline instead of DAG.
        # See .cursor/plans/snapshot-public-contracts-dag-integration.md, section 7.
        try:
            outcome = await self._registry.resolve(section).apply(section, context)
        except SectionHandlerContractError as error:
            raise PublicationInfrastructureError("invalid handler apply output") from error
        if isinstance(outcome, SectionRefused):
            raise _ApplyRefused(outcome)
        self._receipts.validate(section, outcome, context, bases, section_index=section_index)
        return outcome
