"""Time composition gates both registration entry points before mutation."""
import unittest
from unittest.mock import patch

from app.application.commandContracts.commandContractVerifier import CommandContractVerifier
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.nodes.time import registration as time
from app.application.engine.nodes.time.timeSettings import registration as settings
from app.application.worldData.timeSettings import contractAdmission as admission
from tests.commandContracts.test_admission_aggregation import request


class RegistrationTests(unittest.TestCase):
    def test_success_admits_once_per_entry(self):
        for entry, count in ((time.register_time_nodes, 12), (settings.register_time_settings_nodes, 11)):
            with self.subTest(entry=entry.__name__):
                registry = NodeRegistry()
                with patch.object(admission.CommandContractVerifier, "staticUnionVerify",
                                  autospec=True, side_effect=CommandContractVerifier.staticUnionVerify) as verify:
                    entry(registry)
                self.assertEqual(len(registry.ids()), count)
                verify.assert_called_once()

    def test_full_refusal_preserves_empty_and_populated_registry(self):
        refusal = CommandContractVerifier().staticUnionVerify(request())
        self.assertEqual(len(refusal.issues), 7)
        for entry in (time.register_time_nodes, settings.register_time_settings_nodes):
            for populated in (False, True):
                with self.subTest(entry=entry.__name__, populated=populated):
                    registry = NodeRegistry()
                    if populated:
                        time.register_time_nodes(registry)
                    before = registry.graph_registrations()
                    with patch.object(admission.CommandContractVerifier, "staticUnionVerify", return_value=refusal):
                        with self.assertRaises(admission.TimeContractAdmissionError) as caught:
                            entry(registry)
                    self.assertIs(caught.exception.result, refusal)
                    self.assertEqual(caught.exception.result.issues, refusal.issues)
                    after = registry.graph_registrations()
                    self.assertEqual(after, before)
                    self.assertTrue(all(a is b for a, b in zip(after, before)))
