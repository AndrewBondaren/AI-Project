"""Regression checks for the shell policy; submitted commands are never run."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from deny_patch_cli import GIT_DIFF_PREFIX, refusal


class ShellPolicyTests(unittest.TestCase):
    def test_git_diff_readonly_modes(self):
        prefix = "git " + " ".join(GIT_DIFF_PREFIX)
        for suffix in ["--cached", "--cached --stat HEAD", "--cached HEAD -- AGENTS.md", "--no-index -- .codex/config.toml AGENTS.md"]:
            with self.subTest(suffix=suffix):
                self.assertIsNone(refusal({"cmd": prefix + " " + suffix, "login": False}))

    def test_git_diff_escape_attempts(self):
        prefix = "git " + " ".join(GIT_DIFF_PREFIX)
        commands = ["git diff", "git apply x", "git -c alias.diff=x diff", prefix + " HEAD"]
        for suffix in [
            "--cached --output=x", "--cached --output x", "--cached --ext-diff",
            "--cached --textconv", "--cached --submodule=diff", "--cached -c core.fsmonitor=x",
            "--cached --no-index -- a b", "--no-index -- a", "--no-index -- a b c",
            '--cached --"output"=x', "--cached > x", "--cached | git apply", "--cached; git reset",
        ]:
            commands.append(prefix + " " + suffix)
        for flag in GIT_DIFF_PREFIX:
            commands.append(prefix.replace(flag, "", 1) + " --cached")
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNotNone(refusal({"cmd": command, "login": False}))
        self.assertIsNotNone(refusal({"cmd": prefix + " --cached", "login": False, "sandbox_permissions": "require_escalated"}))

    def test_search_and_read(self):
        commands = [
            "Get-Content -literalpath .codex/config.toml",
            "Get-ChildItem -path .codex -file",
            "rg --no-config --files -g '*.py' .codex",
            "rg --no-config -n -C 2 'hooks|matcher' .codex/config.toml",
            r"rg --no-config -n '^def .*\(' .codex/deny_patch_cli.py",
            "rg --no-config -C3 -e hooks -e matcher .codex",
            "rg --no-config --max-count 2 -t py 'refusal' .codex",
            "rg --no-config -F -e '--pre' .codex",
            "rg --no-config -e '$value; literal | text' .codex",
        ]
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(refusal({"cmd": command, "login": False}))

    def test_writes_and_shell_syntax(self):
        commands = [
            "Set-Content x test", "Add-Content x test", "Out-File x",
            "New-Item -ItemType Directory x", "Remove-Item x",
            "Copy-Item x y", "Move-Item x y", "apply_patch x",
            "python -c pass", "cmd /c mkdir x", "powershell -Command exit",
            "Get-Content x > y", "Get-Content x >> y",
            "Get-Content x | Set-Content y", "Get-Content x; New-Item y",
            "Get-Content x\nNew-Item y", "Get-Content $(New-Item x)",
            'Get-Content "$env:TEMP"', "Get-Content `x", "git checkout -- x",
            'rg --no-config --"pre" python pattern',
            "rg --no-config --'pre' python pattern",
            "rg --no-config --pre python pattern",
            "rg --no-config --pre=python pattern",
            "rg --no-config --pre-glob '*.py' pattern",
            "rg --no-config -e x --pre python",
            "rg -e --no-config pattern", "rg --no-config -C",
            "rg --no-config -C --pre python", "rg --no-config -C -1 pattern",
            'rg --no-config "x""y"', "rg --no-config 'x''y'",
            "rg --no-config \u2018x\u2019", "rg --no-config @args",
        ]
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNotNone(refusal({"cmd": command, "login": False}))

    def test_options_and_invalid_input(self):
        for extra in [
            {"sandbox_permissions": "require_escalated"},
            {"sandbox_permissions": None}, {"login": True},
            {"login": None}, {"tty": True}, {"shell": "cmd.exe"},
        ]:
            with self.subTest(extra=extra):
                self.assertIsNotNone(refusal({"cmd": "Get-Content x", "login": False, **extra}))
        for value in [None, [], {}, {"cmd": 1}, {"cmd": "Get-Content x"}]:
            self.assertIsNotNone(refusal(value))

    def test_hook_protocol(self):
        script = str(Path(__file__).with_name("deny_patch_cli.py"))
        for payload in ["{", "null", "{}", json.dumps({"tool_input": {"cmd": "New-Item x", "login": False}})]:
            result = subprocess.run([sys.executable, "-I", "-B", script], input=payload, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
        result = subprocess.run([sys.executable, "-I", "-B", script], input=json.dumps({"tool_input": {"command": "Get-Content x", "login": False}}), text=True, capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
