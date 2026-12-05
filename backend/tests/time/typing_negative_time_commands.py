"""Expected diagnostics at concrete constructors and Time boundaries."""
from typing import Literal

from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommand, TimeSettingsCommandKind as Kind
from app.dataModel.world.settings.timeOperations.changes import CalendarCreate, CalendarUpdate
from app.dataModel.world.settings.timeOperations.batch import PrepareTimeSettingsBatch


def consume(command: TimeSettingsCommand) -> None:
    pass


def rejected(create: CalendarCreate, update: CalendarUpdate, kind: Kind) -> None:
    CommandEnvelope[Literal[Kind.CALENDAR_CREATE], CalendarCreate](kind=Kind.CALENDAR_UPDATE, command=create)  # EXPECT: reportArgumentType
    CommandEnvelope[Literal[Kind.CALENDAR_CREATE], CalendarCreate](kind=Kind.CALENDAR_CREATE, command=update)  # EXPECT: reportArgumentType
    incompatible = CommandEnvelope[Literal[Kind.CALENDAR_CREATE], CalendarUpdate](kind=Kind.CALENDAR_CREATE, command=update)
    broad = CommandEnvelope[Kind, CalendarCreate](kind=kind, command=create)
    consume(incompatible)  # EXPECT: reportArgumentType
    consume(broad)  # EXPECT: reportArgumentType
    PrepareTimeSettingsBatch(commands=(incompatible,))  # EXPECT: reportArgumentType
    PrepareTimeSettingsBatch(commands=(broad,))  # EXPECT: reportArgumentType
