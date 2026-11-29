"""Check the containing repository's CHANGELOG.md, when it has one."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


CHECKER = Path(__file__).resolve().parents[1] / "check-changelog.py"
ROOT = Path(__file__).resolve().parents[5]


class RepositoryChangelogTests(unittest.TestCase):
    def test_repository_changelog(self) -> None:
        changelog = ROOT / "CHANGELOG.md"
        if not (ROOT / "skills" / "README.md").is_file() or not changelog.is_file():
            self.skipTest("No source repository changelog")
        result = subprocess.run([sys.executable, str(CHECKER), "--path", str(changelog)], capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
