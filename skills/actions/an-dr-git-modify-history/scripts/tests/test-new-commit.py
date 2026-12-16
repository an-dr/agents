"""Check the commit message the recorder assembles from its arguments."""

from __future__ import annotations

import runpy
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
NEW_COMMIT = runpy.run_path(str(SCRIPTS / "new-commit.py"))
GIT_ERROR = NEW_COMMIT["GitError"]
compose = NEW_COMMIT["compose_message"]


class ComposeMessageTests(unittest.TestCase):
    def test_subject_carries_scope_and_breaking_mark(self) -> None:
        message = compose("fix", "ci", "cap cargo features", "BREAKING CHANGE: the flag is gone", True, [])
        self.assertEqual(message, "fix(ci)!: cap cargo features\n\nBREAKING CHANGE: the flag is gone\n")
        self.assertEqual(compose("docs", "", "say less", None, False, []), "docs: say less\n")

    def test_entries_become_changes_under_the_problem(self) -> None:
        message = compose(
            "fix", None, "split the value", None, False, ["  one line  ", "", "- already marked"], "It broke."
        )
        expected = "fix: split the value\n\nProblem:\nIt broke.\n\nChanges:\n- one line\n- already marked\n"
        self.assertEqual(message, expected)

    def test_prose_paragraphs_become_single_lines(self) -> None:
        message = compose("fix", None, "join it", None, False, [], "one\ntwo  three\n\nfour")
        expected = "fix: join it\n\nProblem:\none two three\n\nfour\n"
        self.assertEqual(message, expected)

    def test_trade_offs_become_a_list_and_need_no_problem(self) -> None:
        message = compose("perf", None, "cache the index", None, False, [], None, ["uses more memory", "- starts slower"])
        self.assertEqual(message, "perf: cache the index\n\nTrade-offs:\n- uses more memory\n- starts slower\n")

    def test_footers_follow_the_sections(self) -> None:
        message = compose("feat", "api", "add a route", "Refs: #12\r\n\r\n\r\nReviewed-by: me", False, [], "No route.")
        self.assertEqual(message, "feat(api): add a route\n\nProblem:\nNo route.\n\nRefs: #12\nReviewed-by: me\n")

    def test_breaking_change_requires_its_footer(self) -> None:
        with self.assertRaises(GIT_ERROR):
            compose("feat", None, "drop a flag", "Refs: #12", True, [])
        message = compose("feat", None, "drop a flag", "BREAKING CHANGE: the flag is gone", True, [])
        self.assertTrue(message.endswith("\n\nBREAKING CHANGE: the flag is gone\n"))


if __name__ == "__main__":
    unittest.main()
