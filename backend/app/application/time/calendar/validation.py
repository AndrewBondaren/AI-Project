from app.dataModel.validation.diagnostics.validatorAggregationHelper import ValidatorAggregationHelper
from app.dataModel.registryKey import RegistryKey
from app.dataModel.fields.checkedPath import CheckedPath
from app.dataModel.fields.fieldRef import FieldRef
from app.dataModel.fields.validatedFieldPath import ValidatedFieldPath
from app.dataModel.world.calendar.dates.anchor import CalendarAnchor, CalendarOrigin
from app.dataModel.world.calendar.dates.clock import CalendarClockTime
from app.dataModel.world.calendar.epochs.registry import WorldCalendarEpochRegistry
from app.dataModel.world.calendar.epochs.epoch import WorldCalendarEpoch
from app.dataModel.world.calendar.projection.errors import CalendarFieldIssue, CalendarIssueCode
from app.dataModel.world.calendar.definitions.definition import CalendarDefinition, CalendarEntry
from app.dataModel.world.calendar.definitions.registry import WorldCalendarRegistry
from app.dataModel.world.calendar.projection.errors import CalendarBudgetExceeded, CalendarInvalid
from app.dataModel.world.calendar.projection.request import CalendarBudget, ValidateCalendarInput
from app.dataModel.world.calendar.projection.result import CalendarValidated
from app.dataModel.world.calendar.rules.edits import InsertSpanRule, RemoveSpanRule
from app.dataModel.world.settings.timeSettings import WorldTimeSettings
from .ordinal import CalendarIndex
from .rules import ExhaustedBudget, InvalidCalendar, Work


def _validate_definition(definition: CalendarDefinition, work: Work,
                         path: CheckedPath[WorldTimeSettings, CalendarDefinition],
                         issues: ValidatorAggregationHelper[CalendarFieldIssue] | None) -> CalendarIndex | None:
    rejected = False

    def reject[T](field: FieldRef[CalendarDefinition, T], message: str) -> None:
        nonlocal rejected
        rejected = True
        diagnostic = CalendarFieldIssue(path=path.field(field).freeze(),
                                        code=CalendarIssueCode.INVALID_CALENDAR, message=message)
        if issues is None:
            raise InvalidCalendar(diagnostic.path, message)
        issues.add(diagnostic)

    spans = {s.system_span for s in definition.spans.entries}
    seasons = {s.system_season for s in definition.seasons.entries}
    base = definition.base_year
    if len({s.span for s in base}) != len(base):
        reject(FieldRef(lambda: CalendarDefinition, lambda value: value.base_year), "duplicate occurrence")
    values = list(base)
    for rule in definition.rules:
        if isinstance(rule, RemoveSpanRule):
            if rule.span not in spans:
                reject(FieldRef(lambda: CalendarDefinition, lambda value: value.rules), "unknown removed span")
        else:
            values.append(rule.value)
            if isinstance(rule, InsertSpanRule) and rule.after is not None and rule.after not in spans:
                reject(FieldRef(lambda: CalendarDefinition, lambda value: value.rules), "unknown insertion anchor")
    if any(s.span not in spans or (s.season is not None and s.season not in seasons) for s in values):
        reject(FieldRef(lambda: CalendarDefinition, lambda value: value.spans), "unknown span or season")
    if rejected:
        return None
    try:
        return CalendarIndex(definition, work)
    except InvalidCalendar as error:
        raise error.under(path, CalendarDefinition) from error


def validated_indexes(settings: WorldTimeSettings, budget: CalendarBudget, issues: ValidatorAggregationHelper[CalendarFieldIssue] | None = None, *, work: Work | None = None) -> dict[RegistryKey[WorldCalendarRegistry], CalendarIndex]:
    if work is None:
        work = Work.from_budget(budget)
    def record(path: ValidatedFieldPath, message: str) -> None:
        if issues is None:
            raise InvalidCalendar(path, message)
        issues.add(CalendarFieldIssue(path=path, code=CalendarIssueCode.INVALID_CALENDAR, message=message))

    indices = {}
    for i, entry in enumerate(settings.calendars.entries):
        prefix = CheckedPath.root(WorldTimeSettings).field(
            FieldRef(lambda: WorldTimeSettings, lambda value: value.calendars)
        ).field(FieldRef(lambda: WorldCalendarRegistry, lambda value: value.entries)).item(i)
        definition_path = prefix.field(FieldRef(lambda: CalendarEntry, lambda value: value.definition))
        origin_path = prefix.field(FieldRef(lambda: CalendarEntry, lambda value: value.anchor)).field(
            FieldRef(lambda: CalendarAnchor, lambda value: value.origin))
        definition = entry.definition
        periods = definition.periods.entries
        starts = {p.start for p in periods}
        if (0, 0) not in starts or max(starts) >= (settings.hours_per_day, 0) or len(starts) != len(periods):
            record(definition_path.field(FieldRef(lambda: CalendarDefinition, lambda value: value.periods)).freeze(), "invalid period boundaries")
        if definition.week_anchor_index >= max(1, len(definition.weekdays.entries)):
            record(definition_path.field(FieldRef(lambda: CalendarDefinition, lambda value: value.week_anchor_index)).freeze(), "invalid weekday anchor")
        if entry.anchor.origin.time.hour >= settings.hours_per_day:
            record(origin_path.field(FieldRef(lambda: CalendarOrigin, lambda value: value.time)).field(
                FieldRef(lambda: CalendarClockTime, lambda value: value.hour)).freeze(), "hour outside day")
        try:
            index = _validate_definition(definition, work, definition_path, issues)
        except InvalidCalendar as error:
            record(error.path, str(error))
            continue
        if index is None:
            continue
        indices[definition.system_calendar] = index
        try:
            index.ordinal(entry.anchor.origin.date)
        except InvalidCalendar as error:
            record(error.under(origin_path, CalendarOrigin).path, str(error))
    if settings.calendars.entry_for(settings.selected) is None:
        record(CheckedPath.root(WorldTimeSettings).field(
            FieldRef(lambda: WorldTimeSettings, lambda value: value.selected)).freeze(), "unknown selected calendar")
    seen = set()
    for i, epoch in enumerate(settings.epochs.entries):
        epoch_path = CheckedPath.root(WorldTimeSettings).field(
            FieldRef(lambda: WorldTimeSettings, lambda value: value.epochs)).field(
            FieldRef(lambda: WorldCalendarEpochRegistry, lambda value: value.entries)).item(i)
        key = epoch.calendar, epoch.start_seconds, epoch.start_nanoseconds
        if key in seen or settings.calendars.entry_for(epoch.calendar) is None:
            record(epoch_path.freeze(), "invalid epoch calendar or duplicate start")
        if epoch.calendar in indices:
            try:
                indices[epoch.calendar].astronomical(epoch.start_year_label)
            except InvalidCalendar as error:
                record(epoch_path.field(FieldRef(lambda: WorldCalendarEpoch, lambda value: value.start_year_label)).freeze(), str(error))
        seen.add(key)
    return indices


def invalid(error: InvalidCalendar) -> CalendarInvalid:
    return CalendarInvalid(issues=(CalendarFieldIssue(path=error.path, code=CalendarIssueCode.INVALID_CALENDAR, message=str(error)),))


class CalendarValidator:
    @staticmethod
    def validate(request: ValidateCalendarInput) -> CalendarValidated | CalendarInvalid | CalendarBudgetExceeded:
        issues = ValidatorAggregationHelper((CalendarFieldIssue,))
        try:
            validated_indexes(request.settings, request.budget, issues)
        except ExhaustedBudget:
            return CalendarBudgetExceeded(budget=request.budget)
        except InvalidCalendar as error:
            return invalid(error)
        if facts := issues.snapshot():
            return CalendarInvalid(issues=facts)
        return CalendarValidated(settings=request.settings)
