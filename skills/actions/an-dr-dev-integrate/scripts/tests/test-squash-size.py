"""A squash that would land one commit over the commit size maximum is refused; a smaller one is allowed."""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("test_landing", HERE / "test-landing.py")
landing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(landing)

COMMIT_MESSAGE_SKILL = str(landing.SCRIPTS.parents[2] / "conventions" / "an-dr-convention-commit")


def lines(count: int) -> str:
    return "".join(f"line {number}\n" for number in range(count))


class SquashSizeTests(unittest.TestCase):
    def squash(self, files: dict[str, int]) -> tuple[int, str, landing.Branch]:
        temporary = tempfile.mkdtemp(prefix="integrate-size-")
        branch = landing.Branch(temporary)
        for path, count in files.items():
            branch.commit(path, lines(count), f"feat: add {Path(path).stem}")
        point = branch.git("merge-base", "origin/dev", "HEAD").stdout.strip()
        code, output = branch.step("integrate-2-squash.py", "--hash", point, "--message", "feat: add the parts",
                                   "--commit-message-skill", COMMIT_MESSAGE_SKILL, "--base-branch", "dev")
        return code, output, branch

    def test_oversized_squash_is_refused(self) -> None:
        code, output, branch = self.squash({"a.txt": 600, "b.txt": 600})
        self.assertNotEqual(code, 0, output)
        self.assertIn("1200 changed lines", output)
        self.assertEqual(branch.git("rev-list", "--count", "origin/dev..HEAD").stdout.strip(), "2", "Commits were squashed.")

    def test_lock_files_do_not_count(self) -> None:
        code, output, _ = self.squash({"a.txt": 600, "package-lock.json": 900})
        self.assertEqual(code, 0, output)

    def test_check_script_reports_size(self) -> None:
        temporary = tempfile.mkdtemp(prefix="integrate-size-")
        branch = landing.Branch(temporary)
        branch.commit("a.txt", lines(1001), "feat: add a")
        code, output = branch.step("check-squash-size.py", "--base-branch", "dev")
        self.assertNotEqual(code, 0, output)
        self.assertIn("1001 changed lines", output)


if __name__ == "__main__":
    unittest.main()
