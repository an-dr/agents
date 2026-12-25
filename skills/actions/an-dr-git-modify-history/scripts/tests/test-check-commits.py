"""check-commits.py sizes every commit after the base and separates problems from questions."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "check-commits.py"


class CheckCommitsTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="check-commits-")
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "core.autocrlf", "false")
        self.commit("base.txt", 1, "chore: initial")
        self.git("switch", "-q", "-c", "feature/x")

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", *arguments], cwd=self.work, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout

    def commit(self, path: str, lines: int, message: str) -> None:
        (self.work / path).parent.mkdir(parents=True, exist_ok=True)
        (self.work / path).write_text("".join(f"{path} {n}\n" for n in range(lines)), encoding="utf-8", newline="\n")
        self.git("add", "-f", "--", path)
        self.git("commit", "-q", "-m", message)

    def check(self, *arguments: str) -> tuple[int, dict[str, list[str]], str]:
        result = subprocess.run([sys.executable, str(SCRIPT), "--base", "main", *arguments], cwd=self.work,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        rows = [[cell.strip() for cell in line.strip("|").split(" | ")] for line in result.stdout.splitlines() if line.startswith("| ")]
        return result.returncode, {row[3]: row for row in rows if len(row) >= 6}, result.stdout + result.stderr

    def test_size_boundaries_are_questions_not_problems(self) -> None:
        for lines in (100, 101, 1000, 1001):
            self.commit(f"{lines}.txt", lines, f"feat: add {lines}")
        code, rows, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertEqual([rows[f"feat: add {n}"][2] for n in (100, 101, 1000, 1001)], ["100", "101", "1000", "1001"])
        self.assertIn("small", rows["feat: add 100"][5])
        self.assertEqual(rows["feat: add 101"][5].strip(" |"), "")
        self.assertEqual(rows["feat: add 1000"][5].strip(" |"), "")
        self.assertIn("over 1000", rows["feat: add 1001"][5])

    def test_lock_files_and_moves_do_not_count(self) -> None:
        self.commit("web/package-lock.json", 5000, "build: lock the packages")
        self.commit("long.txt", 600, "feat: add a long file")
        self.git("mv", "long.txt", "moved.txt")
        self.git("commit", "-q", "-m", "refactor: move the long file")
        _, rows, _ = self.check()
        self.assertEqual(rows["build: lock the packages"][2], "0")
        self.assertEqual(rows["refactor: move the long file"][2], "0")

    def test_problems_fail(self) -> None:
        self.commit("a.txt", 5, "feat: add a")
        self.git("revert", "--no-edit", "HEAD")
        self.commit("b.txt", 5, "fixup! feat: add a")
        self.commit("tmp-notes.md", 5, "docs: keep notes")
        self.commit(".transparent-agent/progress.json", 5, "DO-NOT-MERGE: save the state")
        self.commit("c.txt", 5, "feat: add c")
        code, rows, output = self.check()
        self.assertEqual(code, 1, output)
        self.assertEqual(rows["feat: add a"][4], "")
        self.assertIn("revert", rows['Revert "feat: add a"'][4])
        self.assertIn("unfinished", rows["fixup! feat: add a"][4])
        self.assertIn("work file", rows["docs: keep notes"][4])
        self.assertIn("below work", rows["DO-NOT-MERGE: save the state"][4])

    def test_state_at_the_tip_is_allowed(self) -> None:
        self.commit("a.txt", 200, "feat: add a")
        self.commit(".transparent-agent/progress.json", 5, "DO-NOT-MERGE: save the state")
        code, _, output = self.check()
        self.assertEqual(code, 0, output)
        self.assertIn("2 commit(s): 0 up to 100 lines", output)

    def test_unknown_base_and_empty_range(self) -> None:
        self.assertEqual(self.check()[0], 0)
        result = subprocess.run([sys.executable, str(SCRIPT), "--base", "missing"], cwd=self.work, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
