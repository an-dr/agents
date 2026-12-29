"""The status table prints its dash and any goal, whatever the console code page."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
WIP = SCRIPTS.parents[1] / "an-dr-ai-use-wip-data"
TRANSPARENT = SCRIPTS.parents[3] / "external/transparent-agent/plugins/transparent-agent/skills/transparent-agent"
TEXT = "add the экспорт → 日本"
# The code page Windows gives a pipe; it can carry none of the characters above.
LEGACY = {**os.environ, "PYTHONIOENCODING": "cp1252"}


class OutputEncodingTests(unittest.TestCase):
    def run_in(self, folder: str, *command: str) -> str:
        result = subprocess.run(command, cwd=folder, env=LEGACY, capture_output=True, check=False)
        output = (result.stdout + result.stderr).decode("utf-8")
        self.assertEqual(result.returncode, 0, output)
        return output

    def new_repository(self, folder: str) -> None:
        for arguments in (("init", "-q", "-b", "main"), ("config", "user.name", "Test"), ("config", "user.email", "test@example.invalid"),
                          ("commit", "-q", "--allow-empty", "-m", "chore: initial")):
            self.run_in(folder, "git", *arguments)

    def test_the_status_table(self) -> None:
        with tempfile.TemporaryDirectory(prefix="encoding-") as folder:
            self.new_repository(folder)
            command = (sys.executable, str(SCRIPTS / "workflow.py"))
            skills = ("--wip-data-skill", str(WIP), "--transparent-agent-skill", str(TRANSPARENT), "--agent", "Some Agent")
            self.run_in(folder, *command, "start", "--flow", "Vibe", "--goal", TEXT, "--plan", TEXT, *skills)
            output = self.run_in(folder, *command, "status", *skills)
            self.assertIn("| Vibe | active | \u2014 |", output)
            self.assertIn(f"Goal: {TEXT}", output)
            self.assertNotIn("user-output", output, "The status asks to be repeated in the chat.")
            self.assertIn(f"Current step: {TEXT}", output)


if __name__ == "__main__":
    unittest.main()
