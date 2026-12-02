"""Time-owned closed command mapping."""
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Field

from app.dataModel.commandEnvelope import CommandEnvelope
from .changes import HoursChange, CalendarCreate, CalendarUpdate, CalendarSelect, CalendarRemove, EpochCreate, EpochUpdate, EpochRemove


class TimeSettingsCommandKind(StrEnum):
    HOURS_CHANGE = "hours_change"
    CALENDAR_CREATE = "calendar_create"
    CALENDAR_UPDATE = "calendar_update"
    CALENDAR_SELECT = "calendar_select"
    CALENDAR_REMOVE = "calendar_remove"
    EPOCH_CREATE = "epoch_create"
    EPOCH_UPDATE = "epoch_update"
    EPOCH_REMOVE = "epoch_remove"


type TimeSettingsCommand = Annotated[
    CommandEnvelope[Literal[TimeSettingsCommandKind.HOURS_CHANGE], HoursChange]
    | CommandEnvelope[Literal[TimeSettingsCommandKind.CALENDAR_CREATE], CalendarCreate]
    | CommandEnvelope[Literal[TimeSettingsCommandKind.CALENDAR_UPDATE], CalendarUpdate]
    | CommandEnvelope[Literal[TimeSettingsCommandKind.CALENDAR_SELECT], CalendarSelect]
    | CommandEnvelope[Literal[TimeSettingsCommandKind.CALENDAR_REMOVE], CalendarRemove]
    | CommandEnvelope[Literal[TimeSettingsCommandKind.EPOCH_CREATE], EpochCreate]
    | CommandEnvelope[Literal[TimeSettingsCommandKind.EPOCH_UPDATE], EpochUpdate]
    | CommandEnvelope[Literal[TimeSettingsCommandKind.EPOCH_REMOVE], EpochRemove],
    Field(discriminator="kind"),
]
