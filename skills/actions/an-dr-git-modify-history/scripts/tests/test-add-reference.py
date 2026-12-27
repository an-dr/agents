"""Check that a reference reaches the Refs footer of every commit on a branch."""

from __future__ import annotations

import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "add-reference.py"
CONVENTION = SCRIPT.parents[3] / "conventions" / "an-dr-convention-commit"
with_reference = runpy.run_path(str(SCRIPT))["with_reference"]


class MessageTests(unittest.TestCase):
    def test_footer_is_added_or_extended(self) -> None:
        body = "fix: stop it\n\nProblem:\nIt crashed."
        for message, expected in (
            ("fix: stop it", "fix: stop it\n\nRefs: #44\n"),
            (body, body + "\n\nRefs: #44\n"),
            (body + "\n\nCloses: #31", body + "\n\nCloses: #31\nRefs: #44\n"),
            ("fix: stop it\n\nRefs: #31, ABC-1", "fix: stop it\n\nRefs: #44, #31, ABC-1\n"),
            ("fix: stop it\n\nRefs: #31, #44", "fix: stop it\n\nRefs: #44, #31\n"),
            ("fix: stop it\n\nRefs: #44", "fix: stop it\n\nRefs: #44\n"),
        ):
            with self.subTest(message=message):
                self.assertEqual(with_reference(message, "#44"), expected)


class BranchTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="add-reference-test-", ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.commit("chore: initial")
        self.git("switch", "-q", "-c", "feature/x")

    def git(self, *arguments: str) -> str:
        result = subprocess.run(["git", *arguments], cwd=self.repo, capture_output=True, text=True, encoding="utf-8", check=True)
        return result.stdout.strip()

    def commit(self, message: str) -> None:
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def add(self, reference: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--reference", reference, "--range", "main", "--commit-message-skill", str(CONVENTION)],
            cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )

    def test_every_commit_after_the_base_gets_it_once(self) -> None:
        self.commit("feat: add x")
        self.commit("fix: stop y\n\nCloses: #31")
        main = self.git("rev-parse", "main")
        result = self.add("!123")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        trailers = self.git("log", "--format=%s|%(trailers:key=Refs,valueonly,separator=%x2C)", "main..HEAD").splitlines()
        self.assertEqual(trailers, ["fix: stop y|!123", "feat: add x|!123"])
        self.assertEqual(self.git("rev-parse", "main"), main)
        tip = self.git("rev-parse", "HEAD")
        self.assertIn("nothing changed", self.add("!123").stdout)
        self.assertEqual(self.git("rev-parse", "HEAD"), tip)

    def test_a_malformed_commit_stops_it(self) -> None:
        self.commit("feat: add x")
        self.commit("Did some things")
        tip = self.git("rev-parse", "HEAD")
        result = self.add("#44")
        self.assertEqual(result.returncode, 1)
        self.assertIn("history was not touched", result.stdout)
        self.assertEqual(self.git("rev-parse", "HEAD"), tip)
        self.assertEqual(self.add("#44, #31").returncode, 1)


if __name__ == "__main__":
    unittest.main()
