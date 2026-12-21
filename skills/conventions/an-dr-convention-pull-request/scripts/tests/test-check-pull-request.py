"""Check representative valid and broken pull requests."""

from __future__ import annotations

import runpy
import subprocess
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "check-pull-request.py"
MODULE = runpy.run_path(str(SCRIPT))
CHECK = MODULE["check"]
WARNINGS = MODULE["warnings"]
TITLE = "fix(parser): accept empty input files"
BODY = """## Problem

Closes #41. Empty input files crashed the parser and stopped the batch.

## Changes

- Return an empty document for a zero-byte file

## Trade-offs

- empty files no longer warn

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
            ("fix(parser): " + "x" * 52, BODY, "limit is 64"),
            ("oops: accept empty files", BODY, "not one of"),
            (TITLE, "Opening sentence.\n\n" + BODY, "opens with '## Problem'"),
            (TITLE, BODY.replace("## Problem", "## Why"), "'Why' is not one of"),
            (TITLE, BODY.replace("## Changes", "## Summary"), "'Summary' is not one of"),
            (TITLE, BODY.replace("## Changes", "## Summary"), "needs a '## Changes' section"),
            (TITLE, BODY.replace("## Trade-offs\n\n- empty files no longer warn\n\n", "") + "\n## Trade-offs\n\nLater.\n", "in the order"),
            (TITLE, BODY + "\n🤖 Generated with [Claude Code](https://claude.com/claude-code)\n", "no AI attribution"),
            (TITLE, BODY + "\nGenerated with Antigravity.\n", "no AI attribution"),
            (TITLE, BODY + "\nCo-Authored-By: Someone <noreply@anthropic.com>\n", "no AI attribution"),
            (TITLE, BODY + "\nThis was written by an AI assistant.\n", "no AI attribution"),
        )
        for title, body, expected in cases:
            with self.subTest(expected=expected):
                problems = CHECK(title, body)
                self.assertTrue(any(expected in problem for problem in problems), problems)

    def test_merge_suffix(self) -> None:
        title = "fix(parser): " + "x" * 54
        self.assertTrue(any("limit is 64" in problem for problem in CHECK(title, BODY)))
        self.assertEqual(CHECK(title, BODY, 6), [])
        self.assertTrue(any("(#123)" in problem for problem in CHECK(title + "xx", BODY, 123)))

    def test_prefix_warning(self) -> None:
        self.assertEqual(WARNINGS(TITLE), [])
        self.assertTrue(WARNINGS("feat(core-ui-graph-view): fit the toolbar"))
        self.assertEqual(CHECK("feat(core-ui-graph-view): fit the toolbar", BODY), [])

    def test_cli(self) -> None:
        ok = subprocess.run([sys.executable, str(SCRIPT), "--title", TITLE, "--body", BODY], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = subprocess.run([sys.executable, str(SCRIPT), "--title", "bad", "--body", BODY], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("| Problem |", bad.stdout)


if __name__ == "__main__":
    unittest.main()
