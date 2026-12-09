"""History faults remain infrastructure failures; no business refusal conversion."""

from app.application.publication.errors import PublicationInfrastructureError
from app.dataModel.time.results.history import TimeHistoryFault
from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper


class TimeHistoryInfrastructureError(PublicationInfrastructureError):
    def __init__(self, issues: tuple[TimeHistoryFault, ...]) -> None:
        if type(issues) is not tuple or not issues:
            raise ValueError("history infrastructure failure requires a nonempty tuple")
        errors = ValidatorAggregationHelper((TimeHistoryFault,))
        for issue in issues:
            errors.add(issue)
        self.issues = errors.snapshot()
        super().__init__(self.issues)
