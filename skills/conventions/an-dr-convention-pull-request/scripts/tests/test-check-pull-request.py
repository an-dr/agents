"""Check representative valid and broken pull requests."""

from __future__ import annotations

import runpy
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "check-pull-request.py"
CHECK = runpy.run_path(str(SCRIPT))["check"]
TITLE = "fix(parser): accept empty input files"
BODY = """Empty input files crashed the parser; they now yield an empty result.

## Changes

- Return an empty document for a zero-byte file

## Why

Closes #41.

## How to verify

- `python -m pytest`
"""


class PullRequestTests(unittest.TestCase):
    def test_valid(self) -> None:
        self.assertEqual(CHECK(TITLE, BODY), [])
        self.assertEqual(CHECK("feat(install): link the skills into the Claude Code directory", BODY), [])

    def test_breaks(self) -> None:
        cases = (
            ("Fix the parser", BODY, "type(scope): summary"),
            ("fix(parser): Accept empty files", BODY, "uppercase"),
            ("fix(parser): accept empty files.", BODY, "period"),
            ("fix(parser): " + "x" * 70, BODY, "limit is 72"),
            ("oops: accept empty files", BODY, "not one of"),
            (TITLE, "## Changes\n\n- x\n", "opens with one or two sentences"),
            (TITLE, BODY.replace("## Changes", "## Summary"), "'Summary' is not one of"),
            (TITLE, BODY.replace("## Why\n\nCloses #41.\n\n", "") + "\n## Why\n\nLater.\n", "in the order"),
            (TITLE, BODY + "\n🤖 Generated with [Claude Code](https://claude.com/claude-code)\n", "no AI attribution"),
            (TITLE, BODY + "\nGenerated with Antigravity.\n", "no AI attribution"),
            (TITLE, BODY + "\nCo-Authored-By: Someone <noreply@anthropic.com>\n", "no AI attribution"),
            (TITLE, BODY + "\nThis was written by an AI assistant.\n", "no AI attribution"),
        )
        for title, body, expected in cases:
            with self.subTest(expected=expected):
                problems = CHECK(title, body)
                self.assertTrue(any(expected in problem for problem in problems), problems)

    def test_cli(self) -> None:
        ok = subprocess.run([sys.executable, str(SCRIPT), "--title", TITLE, "--body", BODY], capture_output=True, text=True, check=False)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = subprocess.run([sys.executable, str(SCRIPT), "--title", "bad", "--body", BODY], capture_output=True, text=True, check=False)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("| Problem |", bad.stdout)


if __name__ == "__main__":
    unittest.main()
