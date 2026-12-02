import json
import unittest
from unittest.mock import patch

from app.application.time.calendar.validation import CalendarValidator
from app.dataModel.world.calendar.projection.errors import CalendarInvalid
from app.dataModel.world.calendar.projection.request import CalendarBudget, ValidateCalendarInput
from app.dataModel.world.settings.timeSettings import WorldTimeSettings
from tests.time.test_time_core import custom_settings


class CalendarDiagnosticsTests(unittest.TestCase):
    def test_independent_definition_errors_skip_index_and_survive_transport(self):
        raw = custom_settings().model_dump(mode="json")
        definition = raw["calendars"]["entries"][0]["definition"]
        definition["base_year"].append(definition["base_year"][0].copy())
        definition["rules"][0]["after"] = "missing_anchor"
        settings = WorldTimeSettings.model_validate_json(json.dumps(raw))
        request = ValidateCalendarInput(settings=settings,
            budget=CalendarBudget(max_year_patterns=100, max_rule_checks=100))
        with patch("app.application.time.calendar.validation.CalendarIndex") as index:
            result = CalendarValidator.validate(request)
        index.assert_not_called()
        self.assertIsInstance(result, CalendarInvalid)
        assert isinstance(result, CalendarInvalid)
        self.assertEqual([issue.message for issue in result.issues],
                         ["duplicate occurrence", "unknown insertion anchor"])
        self.assertEqual([issue.path.projection() for issue in result.issues], [
            ("calendars", "entries", 0, "definition", "base_year"),
            ("calendars", "entries", 0, "definition", "rules"),
        ])
        self.assertEqual(CalendarInvalid.model_validate_json(result.model_dump_json()), result)

    def test_projection_validation_preserves_full_root(self):
        from app.application.time.calendar.rules import InvalidCalendar
        from app.application.time.calendar.validation import invalid, validated_indexes
        raw = custom_settings().model_dump(mode="json")
        raw["calendars"]["entries"][0]["definition"]["rules"][0]["after"] = "missing_anchor"
        settings = WorldTimeSettings.model_validate_json(json.dumps(raw))
        with self.assertRaises(InvalidCalendar) as caught:
            validated_indexes(settings, CalendarBudget(max_year_patterns=100, max_rule_checks=100))
        result = invalid(caught.exception)
        self.assertEqual(result.issues[0].path.projection(),
                         ("calendars", "entries", 0, "definition", "rules"))
