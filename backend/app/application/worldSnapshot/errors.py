"""A persisted operation cancellation is distinct from cancellation of a call."""
from app.dataModel.artifacts.lifecycle.operation.record import OperationCancelled
from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.worldSnapshot.diagnostics.receiptContract import ReceiptContractIssue, RECEIPT_CONTRACT_ROSTER
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.worldSnapshot.errors.publicFault import SnapshotPublicFault
from app.dataModel.worldSnapshot.diagnostics.sectionSource import SnapshotSourceFault


class SnapshotSourceResolutionError(PublicationInfrastructureError):
    def __init__(self, fault: SnapshotSourceFault) -> None:
        self.fault = SnapshotSourceFault.model_validate(fault, strict=True)
        super().__init__(self.fault.code.value)


class SnapshotPublicError(Exception):
    def __init__(self, fault: SnapshotPublicFault) -> None:
        self.fault = SnapshotPublicFault.model_validate(fault, strict=True)
        super().__init__(self.fault.kind.value)


class SnapshotReceiptContractError(PublicationInfrastructureError):
    def __init__(self, diagnostics: tuple[ReceiptContractIssue, ...]) -> None:
        if type(diagnostics) is not tuple or not diagnostics:
            raise ValueError("diagnostics must be a nonempty tuple of concrete issues")
        errors: ValidatorAggregationHelper[ReceiptContractIssue] = ValidatorAggregationHelper(RECEIPT_CONTRACT_ROSTER)
        for issue in diagnostics:
            errors.add(issue)
        self.diagnostics = errors.snapshot()
        super().__init__(self.diagnostics)


class SnapshotOperationCancelledError(Exception):
    def __init__(self, outcome: OperationCancelled) -> None:
        self.outcome = OperationCancelled.model_validate(outcome, strict=True)
        super().__init__(self.outcome)
