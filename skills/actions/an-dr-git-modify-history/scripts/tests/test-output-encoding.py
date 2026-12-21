"""new-commit.py prints any message, whatever the console code page."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
COMMIT = SCRIPTS.parents[2] / "conventions/an-dr-convention-commit"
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

    def test_a_message_beyond_the_code_page(self) -> None:
        with tempfile.TemporaryDirectory(prefix="encoding-") as folder:
            self.new_repository(folder)
            output = self.run_in(folder, sys.executable, str(SCRIPTS / "new-commit.py"), "--type", "feat", "--summary", TEXT,
                                 "--commit-message-skill", str(COMMIT), "--dry-run")
            self.assertIn(f"feat: {TEXT}", output)


if __name__ == "__main__":
    unittest.main()
