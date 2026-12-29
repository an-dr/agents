"""Check when outdated progress refuses a commit, alone and through new-commit.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]


def git(folder: Path, *arguments: str) -> str:
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid", "-c", "protocol.file.allow=always"]
    return subprocess.run(
        ["git", *identity, *arguments], cwd=folder, capture_output=True, encoding="utf-8", check=True
    ).stdout.strip()


class NewCommitIsAllowedTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.root = self.repository("host")

    def repository(self, name: str) -> Path:
        root = self.folder / name
        root.mkdir()
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "user.name", "Test")
        git(root, "config", "user.email", "test@example.invalid")
        git(root, "commit", "-q", "--allow-empty", "-m", "init")
        return root

    def report(self, root: Path, minutes: float, state: str = "working", **fields: object) -> None:
        at = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        progress = {
            "format": 1,
            "task": "Parse ünits",
            "state": state,
            "updatedAt": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "agent": "Agent A",
            "plan": [{"name": "Write tests", "state": "current"}],
            **fields,
        }
        self.write(root, json.dumps(progress, ensure_ascii=False))

    def write(self, root: Path, text: str) -> None:
        path = root / ".transparent-agent" / "progress.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, folder: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "new-commit-is-allowed.py")],
            cwd=folder or self.root, capture_output=True, encoding="utf-8", check=False,
        )

    def test_allows_without_progress(self) -> None:
        self.assertEqual(self.check().returncode, 0)

    def test_allows_current_progress(self) -> None:
        self.report(self.root, 10)
        self.assertEqual(self.check().returncode, 0)

    def test_refuses_outdated_progress_and_names_the_step_and_agent(self) -> None:
        self.report(self.root, 48)
        (self.root / "nested").mkdir()
        result = self.check(self.root / "nested")
        self.assertEqual(result.returncode, 1)
        for text in ("48 min ago", "Parse ünits", "Write tests", "Agent A"):
            self.assertIn(text, result.stderr)

    def test_allows_waiting_and_finished_work_of_any_age(self) -> None:
        for state in ("waiting", "finished"):
            with self.subTest(state=state):
                self.report(self.root, 5000, state)
                self.assertEqual(self.check().returncode, 0)

    def test_reads_fractions_of_a_second(self) -> None:
        self.report(self.root, 0, updatedAt="2020-01-01T00:00:00.1234567Z")
        self.assertIn("outdated", self.check().stderr)

    def test_refuses_a_file_that_does_not_say_how_current_it_is(self) -> None:
        for text in ("{", "[]", '{"state": "working"}', '{"state": "working", "updatedAt": "2020-99-01T00:00:00Z"}'):
            with self.subTest(text=text):
                self.write(self.root, text)
                result = self.check()
                self.assertEqual(result.returncode, 1)
                self.assertIn("cannot be read", result.stderr)

    def test_nearest_running_work_counts_in_a_submodule(self) -> None:
        source = self.repository("source")
        git(self.root, "submodule", "add", "-q", source.as_posix(), "part")
        part = self.root / "part"
        self.report(self.root, 48)
        self.assertEqual(self.check(part).returncode, 1)
        self.report(part, 5000, "finished")
        self.assertEqual(self.check(part).returncode, 1)
        self.report(part, 1)
        self.assertEqual(self.check(part).returncode, 0)

    def test_new_commit_records_only_when_allowed(self) -> None:
        convention = self.folder / "convention"
        (convention / "scripts").mkdir(parents=True)
        (convention / "scripts" / "check-message.py").write_text("", encoding="utf-8")
        (self.root / "file.txt").write_text("text\n", encoding="utf-8")
        git(self.root, "add", "file.txt")
        command = [
            sys.executable, str(SCRIPTS / "new-commit.py"), "--type", "fix", "--summary", "add the file",
            "--commit-message-skill", str(convention),
        ]

        def record(*extra: str) -> int:
            return subprocess.run([*command, *extra], cwd=self.root, capture_output=True, check=False).returncode

        self.report(self.root, 48)
        self.assertEqual(record("--dry-run"), 0)
        self.assertEqual(record(), 1)
        self.assertEqual(record("--amend"), 1)
        self.assertEqual(git(self.root, "log", "-1", "--format=%s"), "init")
        self.assertEqual(git(self.root, "diff", "--cached", "--name-only"), "file.txt")
        self.report(self.root, 0)
        self.assertEqual(record(), 0)
        self.assertEqual(git(self.root, "log", "-1", "--format=%s"), "fix: add the file")


if __name__ == "__main__":
    unittest.main()
