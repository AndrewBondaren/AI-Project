"""Time composition admission, before any registry mutation."""
from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.application.time.logging.timeOperationLog import TimeOperationLog
from app.dataModel.commandContracts.check import CommandContractCheck, CommandContractCheckResult, CommandUnionDeclaration
from app.dataModel.commandContracts.annotationSupport import CommandAnnotationSupport, RegistryKeyAnnotationSupport
from app.dataModel.annotationPolicy import StrictOnWire
from app.dataModel.world.calendar.scalars import Key
from app.dataModel.world.calendar.catalogs.periods import CalendarPeriodRegistry
from app.dataModel.world.calendar.catalogs.seasons import CalendarSeasonRegistry
from app.dataModel.world.calendar.catalogs.spans import CalendarSpanRegistry
from app.dataModel.world.calendar.catalogs.weekdays import CalendarWeekdayRegistry
from app.dataModel.world.calendar.definitions.registry import WorldCalendarRegistry
from app.dataModel.world.calendar.epochs.registry import WorldCalendarEpochRegistry
from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommand


class TimeContractAdmissionError(Exception):
    def __init__(self, result: CommandContractCheckResult) -> None:
        self.result = result
        super().__init__("Time command contract admission failed")


def admit_time_contracts() -> None:
    support = CommandAnnotationSupport(registry_keys=(
        RegistryKeyAnnotationSupport(Key[WorldCalendarRegistry]),
        RegistryKeyAnnotationSupport(StrictOnWire[Key[WorldCalendarRegistry]]),
        RegistryKeyAnnotationSupport(Key[WorldCalendarEpochRegistry]),
        RegistryKeyAnnotationSupport(StrictOnWire[Key[WorldCalendarEpochRegistry]]),
        RegistryKeyAnnotationSupport(Key[CalendarPeriodRegistry]),
        RegistryKeyAnnotationSupport(StrictOnWire[Key[CalendarPeriodRegistry]]),
        RegistryKeyAnnotationSupport(Key[CalendarSeasonRegistry]),
        RegistryKeyAnnotationSupport(StrictOnWire[Key[CalendarSeasonRegistry]]),
        RegistryKeyAnnotationSupport(Key[CalendarSpanRegistry]),
        RegistryKeyAnnotationSupport(StrictOnWire[Key[CalendarSpanRegistry]]),
        RegistryKeyAnnotationSupport(Key[CalendarWeekdayRegistry]),
        RegistryKeyAnnotationSupport(StrictOnWire[Key[CalendarWeekdayRegistry]]),
    ))
    result = CommandContractVerifier(annotation_support=support).staticUnionVerify(CommandContractCheck(
        declarations=(CommandUnionDeclaration(TimeSettingsCommand),),
    ))
    TimeOperationLog().emit_contract_admission(result)
    if not result.ok:
        raise TimeContractAdmissionError(result)
