"""Direct parent step checks; not Engine execution acceptance."""
import asyncio
import unittest

from pydantic import ValidationError
from typing import Literal
from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommandKind as Kind

from app.application.engine.nodes.time.timeSettings import prepareWorldTimeSettingsChangesNode as parent
from app.application.engine.contracts.invocation.nodeStep import Call
from app.application.engine.contracts.invocation.resumeEvent import CallResults, ReturnedCall, CallCancelled
from app.dataModel.world.settings.timeOperations.batch import PrepareTimeSettingsBatch
from app.dataModel.world.settings.timeOperations.changes import (
    HoursChange, CalendarCreate, CalendarUpdate, CalendarSelect, CalendarRemove,
    EpochCreate, EpochUpdate, EpochRemove,
)
from app.dataModel.world.calendar.epochs.epoch import WorldCalendarEpoch
from app.dataModel.registryKey import RegistryKey
from tests.time import test_time_logging_bindings as fixtures


def step(coroutine):
    # These steps have no awaits; avoid creating a Windows IO event loop.
    try:
        coroutine.send(None)
    except StopIteration as done:
        return done.value
    finally:
        coroutine.close()
    raise AssertionError("unexpected suspension")


class SettingsParentTests(unittest.TestCase):
    def test_routes_and_restored_resume(self):
        fixture = fixtures.ProjectBindingTests()
        fixture.setUp()
        base = fixture.base
        entry = fixture.first
        key = entry.definition.system_calendar
        epoch = WorldCalendarEpoch(system_epoch=RegistryKey("reign"), display_epoch="Reign",
                                   description="", calendar=key, start_seconds=0,
                                   start_nanoseconds=1, start_year_label=10)
        commands = (
            CommandEnvelope[Literal[Kind.HOURS_CHANGE], HoursChange](kind=Kind.HOURS_CHANGE, command=HoursChange(base=base, hours_per_day=30, anchors=())),
            CommandEnvelope[Literal[Kind.CALENDAR_CREATE], CalendarCreate](kind=Kind.CALENDAR_CREATE, command=CalendarCreate(base=base, entry=entry)),
            CommandEnvelope[Literal[Kind.CALENDAR_UPDATE], CalendarUpdate](kind=Kind.CALENDAR_UPDATE, command=CalendarUpdate(base=base, entry=entry)),
            CommandEnvelope[Literal[Kind.CALENDAR_SELECT], CalendarSelect](kind=Kind.CALENDAR_SELECT, command=CalendarSelect(base=base, calendar=key)),
            CommandEnvelope[Literal[Kind.CALENDAR_REMOVE], CalendarRemove](kind=Kind.CALENDAR_REMOVE, command=CalendarRemove(base=base, calendar=key, replacement=key)),
            CommandEnvelope[Literal[Kind.EPOCH_CREATE], EpochCreate](kind=Kind.EPOCH_CREATE, command=EpochCreate(base=base, epoch=epoch)),
            CommandEnvelope[Literal[Kind.EPOCH_UPDATE], EpochUpdate](kind=Kind.EPOCH_UPDATE, command=EpochUpdate(base=base, epoch=epoch)),
            CommandEnvelope[Literal[Kind.EPOCH_REMOVE], EpochRemove](kind=Kind.EPOCH_REMOVE, command=EpochRemove(base=base, epoch=epoch.system_epoch)),
        )
        targets = (parent.HOURS_CHANGE_TARGET, parent.CALENDAR_CREATE_TARGET,
                   parent.CALENDAR_UPDATE_TARGET, parent.CALENDAR_SELECT_TARGET,
                   parent.CALENDAR_REMOVE_TARGET, parent.EPOCH_CREATE_TARGET,
                   parent.EPOCH_UPDATE_TARGET, parent.EPOCH_REMOVE_TARGET)
        node = parent.PrepareWorldTimeSettingsChangesNode()
        for group, target in (*(((command,), target) for command, target in zip(commands, targets)),
                              (commands, parent.BATCH_TARGET)):
            with self.subTest(target=target.node_id):
                value = parent.PrepareWorldTimeSettingsChangesInput(
                    request=PrepareTimeSettingsBatch(commands=group))
                call = step(node.start(value))
                self.assertIsInstance(call, Call)
                self.assertEqual(call.target, target)
                self.assertEqual(call.key, parent.CALL_KEY)
                self.assertIs(call.state, value)
                self.assertEqual(call.input.request, group[0].command if len(group) == 1 else value.request)
                restored = type(value).model_validate_json(value.model_dump_json())
                event = CallResults((ReturnedCall(parent.CALL_KEY, target, CallCancelled()),))
                for state in (value, restored):
                    with self.assertRaises(asyncio.CancelledError):
                        step(node.resume(state, event))

    def test_empty_admission(self):
        with self.assertRaises(ValidationError):
            PrepareTimeSettingsBatch(commands=())
        with self.assertRaises(ValidationError):
            parent.PrepareWorldTimeSettingsChangesInput.model_validate_json('{"request":{"commands":[]}}')
