"""Match exact negative diagnostics, rather than accepting any failing type check."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest


class TimeIntegrationTypingTests(unittest.TestCase):
    def test_exact_port_types(self):
        root = Path(__file__).resolve().parents[3]
        directory = Path(__file__).resolve().parent
        node = shutil.which("node")
        self.assertIsNotNone(node)
        for mode in ("positive", "negative"):
            with self.subTest(mode=mode):
                result = subprocess.run([node, str(root / "node_modules/pyright/index.js"),
                    "-p", str(directory / f"pyrightconfig.integration-{mode}.json"), "--outputjson"],
                    cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=60)
                self.assertEqual(result.returncode, 0 if mode == "positive" else 1, result.stdout + result.stderr)
                diagnostics = json.loads(result.stdout)["generalDiagnostics"]
                fixture = directory / f"typing_{mode}_time_integration.py"
                expected = [(index, match.group(1))
                    for index, line in enumerate(fixture.read_text(encoding="utf-8").splitlines())
                    if (match := re.search(r"# EXPECT: (\w+)", line))]
                actual = []
                for diagnostic in diagnostics:
                    self.assertEqual(Path(diagnostic["file"]).resolve(), fixture.resolve())
                    self.assertEqual(diagnostic["severity"], "error")
                    actual.append((diagnostic["range"]["start"]["line"], diagnostic["rule"]))
                self.assertEqual(sorted(actual), sorted(expected), result.stdout)
