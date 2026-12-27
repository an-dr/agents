"""Exercise every documentation finding against disposable repositories."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "check-docs.py"
GUIDE = "docs/developer-guide"
CLEAN = {
    "docs/index.md": "# Docs\n\n[Use it](user-guide/index.md), [change it](developer-guide/).\n",
    "docs/user-guide/index.md": "# User guide\n\n- [Export](export.md)\n- [Command line](reference/command-line.md)\n",
    "docs/user-guide/export.md": "# Export\n\nSee [the options](reference/command-line.md#the---format-option).\n\n![Window](export/a%20b.png)\n",
    "docs/user-guide/reference/command-line.md": "# Command line\n\n[Below](#the---format-option), [twice](#exit-codes-1)\n\n## The `--format` option\n\n## Exit codes\n\n## Exit codes\n",
    f"{GUIDE}/index.md": "# Developer guide\n\n[Architecture](architecture/index.md), "
    "[roadmap][r], [use cases](use-cases/)\n\n[r]: roadmap.md\n",
    f"{GUIDE}/roadmap.md": "# Roadmap\n\nText.\n",
    f"{GUIDE}/use-cases/index.md": "# Use cases\n\n[CLI](cli.md)\n",
    f"{GUIDE}/use-cases/cli.md": "# CLI\n\nText.\n",
    f"{GUIDE}/architecture/index.md": "# Architecture\n\n[Structure](structure.md), [runtime](runtime/index.md), [decisions](adr/)\n",
    f"{GUIDE}/architecture/structure.md": "# Structure\n\nNot links: `[a](b.md)` and\n\n```md\n[a](b.md)\n```\n\n[Web](https://example.com/x.md)\n",
    f"{GUIDE}/architecture/runtime/index.md": "# Runtime\n\n[Start](start.md)\n",
    f"{GUIDE}/architecture/runtime/start.md": "# Start\n\nText.\n",
    f"{GUIDE}/architecture/adr/ADR-001-use-git.md": "# ADR-001: Use Git\n\nText.\n",
    f"{GUIDE}/architecture/adr/archived/ADR-VSC-002-use-svn.md": "# ADR-VSC-002: Use SVN\n\nSuperseded by [ADR-001](../ADR-001-use-git.md).\n\n## Problem\n\nText.\n",
    "docs/user-guide/export/a b.png": "x",
    "docs/index/logo.svg": "x",
    "docs/README/window.png": "x",
    "docs/.nojekyll": "",
}


class DocumentationTests(unittest.TestCase):
    def check(self, files: dict[str, str]) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory(prefix="check-docs-") as temporary:
            root = Path(temporary)
            subprocess.run(["git", "-C", str(root), "init", "--quiet"], check=True, capture_output=True)
            for relative, text in files.items():
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
                (root / relative).write_text(text, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT), "--path", str(root)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )

    def assert_findings(self, changes: dict[str, str], *expected: str) -> None:
        result = self.check({**CLEAN, **changes})
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for row in expected:
            self.assertIn(row, result.stdout)
        self.assertIn(f"{len(expected)} finding(s).", result.stdout, result.stdout)

    def test_a_correct_folder_and_no_folder_pass(self) -> None:
        for files in (CLEAN, {"README.md": "# X\n"}, {"docs/index.md": "# X\n\nText.\n"}):
            result = self.check(files)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_names_and_places(self) -> None:
        index = {"docs/index.md": CLEAN["docs/index.md"] + "[a](settings.md) [b](adr/)\n"}
        self.assert_findings(
            {**index, "docs/settings.md": "# S\n\nText.\n", "docs/adr/ADR-001-x.md": "# A\n\nText.\n"},
            "| place | `docs/settings.md`", "| place | `docs/adr/`",
        )
        self.assert_findings(
            {f"{GUIDE}/architecture/index.md": CLEAN[f"{GUIDE}/architecture/index.md"] + "[W](web.md)\n",
             f"{GUIDE}/architecture/web.md": "# W\n\nText.\n"},
            f"| place | `{GUIDE}/architecture/web.md`",
        )
        self.assert_findings(
            {"docs/user-guide/My_Page.md": "# M\n\nText.\n", "docs/user-guide/index.md": CLEAN["docs/user-guide/index.md"] + "- [M](My_Page.md)\n"},
            "| name | `docs/user-guide/My_Page.md`",
        )

    def test_missing_index(self) -> None:
        self.assert_findings(
            {f"{GUIDE}/index.md": CLEAN[f"{GUIDE}/index.md"] + "\n[Terms](architecture/concepts/terms.md)\n",
             f"{GUIDE}/architecture/concepts/terms.md": "# Terms\n\nText.\n"},
            f"| index | `{GUIDE}/architecture/concepts/index.md`",
        )
        self.assert_findings(
            {f"{GUIDE}/index.md": CLEAN[f"{GUIDE}/index.md"] + "\n[Save](design/save.md), [CI](contributing/ci.md)\n",
             f"{GUIDE}/design/save.md": "# Save\n\nText.\n", f"{GUIDE}/contributing/ci.md": "# CI\n\nText.\n"},
            f"| index | `{GUIDE}/design/index.md`", f"| index | `{GUIDE}/contributing/index.md`",
        )

    def test_attachments_live_with_their_document(self) -> None:
        for misplaced in ("docs/media/a.png", "docs/a.png", "docs/user-guide/a.png", "docs/user-guide/gone/a.png"):
            with self.subTest(misplaced=misplaced):
                self.assert_findings({misplaced: "x"}, f"| attachment | `{misplaced}`")
        self.assertEqual(self.check({"README.md": "# X\n", "docs/README/a.png": "x"}).returncode, 0)
        self.assertIn("| attachment | `docs/media/a.png`", self.check({"README.md": "# X\n", "docs/media/a.png": "x"}).stdout)
        nested = self.check({**CLEAN, "docs/user-guide/export/steps/1.png": "x"})
        self.assertEqual(nested.returncode, 0, nested.stdout + nested.stderr)

    def test_a_topic_group_needs_no_index(self) -> None:
        result = self.check({
            **CLEAN,
            "docs/user-guide/index.md": CLEAN["docs/user-guide/index.md"] + "- [Web](app/web.md)\n",
            "docs/user-guide/app/web.md": "# W\n\nText.\n",
        })
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_decision_states(self) -> None:
        folder = f"{GUIDE}/architecture/adr"
        for page, status, detail in (
            (f"{folder}/ADR-003-x.md", "Superseded by [ADR-001](ADR-001-use-git.md).", "belongs in archived/"),
            (f"{folder}/ADR-003-x.md", "> Superseded in part by [ADR-001](ADR-001-use-git.md).", "superseded whole"),
            (f"{folder}/ADR-003-x.md", "Supersedes the naming part of [ADR-001](ADR-001-use-git.md).", "superseded whole"),
            (f"{folder}/archived/ADR-003-x.md", "Superseded by ADR-001.", "says why"),
            (f"{folder}/archived/ADR-003-x.md", "Dropped.", "says why"),
            (f"{folder}/archived/ADR-003-x.md", "Cancelled:", "says why"),
            (f"{folder}/ADR-003-x.md", "Rejected: too slow.", "belongs in archived/"),
        ):
            with self.subTest(status=status):
                self.assert_findings({page: f"# ADR-003: X\n\n{status}\n\n## Problem\n\nText.\n"}, f"| adr | `{page}` |")
                self.assertIn(detail, self.check({**CLEAN, page: f"# X\n\n{status}\n\n## Problem\n"}).stdout)
        for reason in ("Cancelled: no longer sold.", "Rejected: too slow."):
            result = self.check({**CLEAN, f"{folder}/archived/ADR-003-x.md": f"# ADR-003: X\n\n{reason}\n\n## Problem\n\nText.\n"})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        active = f"# ADR-003: X\n\nSupersedes [ADR-VSC-002](archived/ADR-VSC-002-use-svn.md).\n\n## Problem\n\nThe superseded tool.\n"
        result = self.check({**CLEAN, f"{folder}/ADR-003-x.md": active})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_unlisted_broken_and_empty_pages(self) -> None:
        self.assert_findings(
            {f"{GUIDE}/techdebt.md": "# Debt\n\nText.\n"},
            f"| unlisted | `{GUIDE}/techdebt.md`",
        )
        self.assert_findings(
            {"docs/user-guide/export.md": "# Export\n\n[Gone](gone.md) and [again](gone.md#x)\n"},
            "| link | `docs/user-guide/export.md` | `gone.md` does not exist.",
        )
        self.assert_findings(
            {"docs/user-guide/export.md": "# Export\n\n[A](reference/command-line.md#gone) and [b](#export) and [c](#nope)\n"},
            "`reference/command-line.md#gone` names no heading.", "`#nope` names no heading.",
        )
        self.assert_findings(
            {f"{GUIDE}/roadmap.md": "# Roadmap\n\n## Next\n\n<!-- later -->\n"},
            f"| empty | `{GUIDE}/roadmap.md`",
        )


if __name__ == "__main__":
    unittest.main()
