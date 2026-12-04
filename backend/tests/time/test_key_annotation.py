"""Time owns the runtime semantics of its complete Key annotation."""
import json
import unittest

from pydantic import TypeAdapter, ValidationError

from app.dataModel.annotationPolicy import StrictOnWire
from app.dataModel.registryKey import RegistryKey
from app.dataModel.world.calendar.scalars import Key
from app.dataModel.world.calendar.catalogs.periods import CalendarPeriodRegistry
from app.dataModel.world.calendar.catalogs.seasons import CalendarSeasonRegistry
from app.dataModel.world.calendar.catalogs.spans import CalendarSpanRegistry
from app.dataModel.world.calendar.catalogs.weekdays import CalendarWeekdayRegistry
from app.dataModel.world.calendar.definitions.registry import WorldCalendarRegistry
from app.dataModel.world.calendar.epochs.registry import WorldCalendarEpochRegistry


class TimeKeyAnnotationTests(unittest.TestCase):
    def test_exact_runtime_type_and_error_in_python_and_json(self):
        for owner in (WorldCalendarRegistry, WorldCalendarEpochRegistry,
                      CalendarPeriodRegistry, CalendarSeasonRegistry,
                      CalendarSpanRegistry, CalendarWeekdayRegistry):
            for annotation in (Key[owner], StrictOnWire[Key[owner]]):
                adapter = TypeAdapter(annotation)
                for mode in ("python", "json"):
                    with self.subTest(owner=owner.__name__, annotation=annotation, mode=mode):
                        def validate(value):
                            return (adapter.validate_python(value, strict=True) if mode == "python"
                                    else adapter.validate_json(json.dumps(value), strict=True))
                        for value in ("abc", "a_b", "a9"):
                            result = validate(value)
                            self.assertIs(type(result), RegistryKey)
                            self.assertEqual(result, value)
                            self.assertEqual(adapter.dump_json(result), json.dumps(value).encode())
                        for value in ("Bad", "a__b", "_abc", "abc_"):
                            with self.assertRaises(ValidationError) as caught:
                                validate(value)
                            errors = caught.exception.errors()
                            self.assertEqual(len(errors), 1)
                            self.assertEqual(errors[0]["type"], "value_error")
                            self.assertEqual(errors[0]["loc"], ())
                            self.assertEqual(errors[0]["msg"], "Value error, expected snake_case key")
