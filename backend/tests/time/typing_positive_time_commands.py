"""Static evidence for all eight Time-owned command pairs."""
from typing import Literal, assert_type

from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommand, TimeSettingsCommandKind as Kind
from app.dataModel.world.settings.timeOperations.changes import HoursChange, CalendarCreate, CalendarUpdate, CalendarSelect, CalendarRemove, EpochCreate, EpochUpdate, EpochRemove
from app.dataModel.world.settings.timeOperations.batch import PrepareTimeSettingsBatch


def accepted(hours: HoursChange, create: CalendarCreate, update: CalendarUpdate,
             select: CalendarSelect, remove: CalendarRemove, epoch_create: EpochCreate,
             epoch_update: EpochUpdate, epoch_remove: EpochRemove) -> PrepareTimeSettingsBatch:
    commands: tuple[TimeSettingsCommand, ...] = (
        CommandEnvelope[Literal[Kind.HOURS_CHANGE], HoursChange](kind=Kind.HOURS_CHANGE, command=hours),
        CommandEnvelope[Literal[Kind.CALENDAR_CREATE], CalendarCreate](kind=Kind.CALENDAR_CREATE, command=create),
        CommandEnvelope[Literal[Kind.CALENDAR_UPDATE], CalendarUpdate](kind=Kind.CALENDAR_UPDATE, command=update),
        CommandEnvelope[Literal[Kind.CALENDAR_SELECT], CalendarSelect](kind=Kind.CALENDAR_SELECT, command=select),
        CommandEnvelope[Literal[Kind.CALENDAR_REMOVE], CalendarRemove](kind=Kind.CALENDAR_REMOVE, command=remove),
        CommandEnvelope[Literal[Kind.EPOCH_CREATE], EpochCreate](kind=Kind.EPOCH_CREATE, command=epoch_create),
        CommandEnvelope[Literal[Kind.EPOCH_UPDATE], EpochUpdate](kind=Kind.EPOCH_UPDATE, command=epoch_update),
        CommandEnvelope[Literal[Kind.EPOCH_REMOVE], EpochRemove](kind=Kind.EPOCH_REMOVE, command=epoch_remove),
    )
    batch = PrepareTimeSettingsBatch(commands=commands)
    assert_type(batch.commands, tuple[TimeSettingsCommand, ...])
    return batch
