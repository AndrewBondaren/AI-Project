"""Reproducible positive and exact negative Time typing evidence."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from typing import Annotated, get_args, get_origin
from types import UnionType

from pydantic import BaseModel

from app.dataModel.commandEnvelope import CommandEnvelope
from app.dataModel.world.settings.timeOperations.command import TimeSettingsCommand
from app.dataModel.world.settings.timeOperations.batch import PrepareTimeSettingsBatch, SettingsBatchInputMismatch
from app.application.engine.nodes.time.timeSettings import prepareWorldTimeSettingsChangesNode as parent
from app.application.engine.nodes.time.timeSettings import prepareTimeSettingsBatchNode as leaf


class TimeCommandTypingTests(unittest.TestCase):
    def test_pyright_exact_diagnostics(self):
        root = Path(__file__).resolve().parents[3]
        directory = Path(__file__).resolve().parent
        node = shutil.which("node")
        self.assertIsNotNone(node)
        cli = root / "node_modules" / "pyright" / "index.js"
        self.assertTrue(cli.is_file())
        for mode in ("positive", "negative"):
            with self.subTest(mode=mode):
                result = subprocess.run(
                    [node, str(cli), "-p", str(directory / f"pyrightconfig.time-{mode}.json"), "--outputjson"],
                    cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=60,
                )
                self.assertEqual(result.returncode, 0 if mode == "positive" else 1,
                                 result.stdout + result.stderr)
                diagnostics = json.loads(result.stdout)["generalDiagnostics"]
                if mode == "positive":
                    self.assertEqual(diagnostics, [])
                    continue
                fixture = directory / "typing_negative_time_commands.py"
                expected = [
                    (index, match.group(1))
                    for index, line in enumerate(fixture.read_text(encoding="utf-8").splitlines())
                    if (match := re.search(r"# EXPECT: (\w+)", line))
                ]
                self.assertEqual(len(expected), 6)
                actual = []
                for diagnostic in diagnostics:
                    self.assertEqual(Path(diagnostic["file"]).resolve(), fixture.resolve())
                    self.assertEqual(diagnostic["severity"], "error")
                    actual.append((diagnostic["range"]["start"]["line"], diagnostic["rule"]))
                self.assertEqual(sorted(actual), sorted(expected), result.stdout)

    def test_public_command_annotations_are_closed(self):
        # Traverse actual transport models, including mismatch output and continuation.
        seen = set()
        envelopes = set()

        def visit(annotation):
            if annotation in seen:
                return
            seen.add(annotation)
            if annotation is TimeSettingsCommand:
                visit(TimeSettingsCommand.__value__)
            elif get_origin(annotation) is Annotated:
                visit(get_args(annotation)[0])
            elif get_origin(annotation) in (tuple, UnionType):
                for argument in get_args(annotation):
                    visit(argument)
            elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
                self.assertIsNot(annotation, CommandEnvelope)
                metadata = annotation.__pydantic_generic_metadata__
                self.assertFalse(metadata["parameters"], annotation)
                if metadata["origin"] is CommandEnvelope:
                    envelopes.add(annotation)
                for field in annotation.model_fields.values():
                    visit(field.annotation)

        for model in (PrepareTimeSettingsBatch, SettingsBatchInputMismatch,
                      parent.PrepareWorldTimeSettingsChangesInput,
                      parent.PrepareWorldTimeSettingsChangesOutput,
                      leaf.PrepareTimeSettingsBatchInput,
                      leaf.PrepareTimeSettingsBatchOutput):
            visit(model)
        self.assertEqual(len(envelopes), 8)


if __name__ == "__main__":
    unittest.main()
