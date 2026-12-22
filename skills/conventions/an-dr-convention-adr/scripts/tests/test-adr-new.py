"""Check numbering, paths, section headings, and title rejection."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "adr-new.py"


class AdrCreationTests(unittest.TestCase):
    def test_numbered_records(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adr-new-") as temporary:
            root = Path(temporary)
            subprocess.run(["git", "-C", str(root), "init", "--quiet"], check=True, capture_output=True)

            def create(title: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run([sys.executable, str(SCRIPT), "--title", title], cwd=root, capture_output=True, text=True, check=False)

            self.assertEqual(create("Use a shared folder").returncode, 0)
            self.assertEqual(create("Keep one wire contract").returncode, 0)
            first = root / "docs/developer-guide/architecture/adr/ADR-001-use-a-shared-folder.md"
            second = root / "docs/developer-guide/architecture/adr/ADR-002-keep-one-wire-contract.md"
            self.assertTrue(first.is_file())
            self.assertTrue(second.is_file())
            self.assertEqual(len(list((root / "docs").rglob("*.*"))), 2)
            text = first.read_text(encoding="utf-8")
            for heading in ("# ADR-001: Use a shared folder", "## Problem", "## Decision", "## Rationale", "## Rejected alternatives"):
                self.assertIn(heading, text)
            self.assertNotEqual(create(" ").returncode, 0)

    def test_an_existing_folder_is_continued(self) -> None:
        with tempfile.TemporaryDirectory(prefix="adr-new-") as temporary:
            root = Path(temporary)
            subprocess.run(["git", "-C", str(root), "init", "--quiet"], check=True, capture_output=True)
            old = root / "docs/adr/ADR-007-old.md"
            old.parent.mkdir(parents=True)
            old.write_text("# ADR-007: Old\n", encoding="utf-8")
            command = [sys.executable, str(SCRIPT), "--title", "Next"]
            self.assertEqual(subprocess.run(command, cwd=root, capture_output=True, check=False).returncode, 0)
            self.assertTrue((root / "docs/adr/ADR-008-next.md").is_file())

            archived = root / "docs/adr/archived/ADR-011-dropped.md"
            archived.parent.mkdir()
            archived.write_text("# ADR-011: Dropped\n", encoding="utf-8")
            self.assertEqual(subprocess.run(command, cwd=root, capture_output=True, check=False).returncode, 0)
            self.assertTrue((root / "docs/adr/ADR-012-next.md").is_file())

            second = root / "docs/developer-guide/architecture/adr/ADR-001-new.md"
            second.parent.mkdir(parents=True)
            second.write_text("# ADR-001: New\n", encoding="utf-8")
            result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 1)
            self.assertIn("several folders", result.stderr)


if __name__ == "__main__":
    unittest.main()
