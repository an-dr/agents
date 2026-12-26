"""A handed-over branch lands cleanly, and any branch without finished handover or with DO-NOT-MERGE commits is refused.

The base and handover status are read from the local untracked state file.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPTS = Path(__file__).resolve().parents[1]
WIP_DATA_SKILL = str(SCRIPTS.parents[1] / "an-dr-ai-use-wip-data")
STATE_FILE = ".transparent-agent/progress.an-dr-agents.json"
STATE = (
    '{ "schemaVersion": 1, "sections": { "workflow": '
    '{ "flow": "Vibe", "phase": "HANDOVER", "baseBranch": "dev", "finishedAt": "2026-12-26T00:00:00Z" } } }'
)
UNFINISHED_STATE = (
    '{ "schemaVersion": 1, "sections": { "workflow": '
    '{ "flow": "Vibe", "phase": "HANDOVER", "baseBranch": "dev", "finishedAt": null } } }'
)


class Branch:
    """A clone with main and dev on its origin and a feature branch cut from dev."""

    def __init__(self, temporary: str) -> None:
        origin = Path(temporary) / "origin.git"
        self.work = Path(temporary) / "work"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], capture_output=True, check=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(self.work)], capture_output=True, check=True)
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.commit("README.md", "base", "chore: initial")
        self.git("push", "-q", "origin", "main")
        self.git("switch", "-q", "-c", "dev")
        self.commit("dev.txt", "dev", "chore: dev work")
        self.git("push", "-q", "-u", "origin", "dev")
        self.git("switch", "-q", "-c", "feature/x")

    def git(self, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *arguments], cwd=self.work, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)

    def commit(self, path: str, content: str, message: str) -> None:
        full = self.work / path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content, encoding="utf-8")
        self.git("add", "-f", "--", path)
        self.git("commit", "-q", "-m", message)

    def hand_over(self, file: str = STATE_FILE, content: str = STATE) -> None:
        full = self.work / file
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content, encoding="utf-8")

    def step(self, script: str, *arguments: str) -> tuple[int, str]:
        command = [sys.executable, str(SCRIPTS / script), "--wip-data-skill", WIP_DATA_SKILL, *arguments]
        result = subprocess.run(command, cwd=self.work, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        return result.returncode, result.stdout + result.stderr


class LandingTests(unittest.TestCase):
    def test_handed_over_branch_lands_without_its_state(self) -> None:
        # The old place is that of a branch handed over before the state moved.
        for file in (STATE_FILE, "tmp-agent-wip.json"):
            with self.subTest(file=file):
                self.land(file)

    def land(self, file: str) -> None:
        with tempfile.TemporaryDirectory(prefix="integrate-land-") as temporary:
            branch = Branch(temporary)
            branch.commit("feature.txt", "feature", "feat: add the feature")
            branch.commit("src/tmp_buffer.txt", "kept", "feat: add a buffer that is not a tmp file")
            branch.hand_over(file)

            code, output = branch.step("integrate-1-check.py")
            self.assertEqual(code, 0, output)
            self.assertIn("Base branch: dev", output, "The base was not read from the local handed-over state.")

            code, output = branch.step("integrate-3-rebase.py")
            self.assertEqual(code, 0, output)
            self.assertEqual(branch.git("config", "--get", "branch.feature/x.an-dr-base").stdout.strip(), "dev")

            code, output = branch.step("integrate-4-finish.py", "--mode", "Commits")
            self.assertEqual(code, 0, output)
            self.assertEqual(branch.git("branch", "--show-current").stdout.strip(), "dev")
            subjects = branch.git("log", "--format=%s", "main..dev").stdout.splitlines()
            self.assertIn("feat: add the feature", subjects)
            self.assertTrue((branch.work / "src/tmp_buffer.txt").exists(), "A file that only contains tmp was lost.")

    def assert_refused(self, build, expected: str) -> None:
        with tempfile.TemporaryDirectory(prefix="integrate-refuse-") as temporary:
            branch = Branch(temporary)
            build(branch)
            head = branch.git("rev-parse", "HEAD").stdout
            for script in ("integrate-1-check.py", "integrate-3-rebase.py"):
                code, output = branch.step(script)
                self.assertNotEqual(code, 0, f"{script} accepted the branch: {output}")
                self.assertIn(expected, output)
            self.assertEqual(branch.git("rev-parse", "HEAD").stdout, head, "A refused branch was changed.")

    def test_revert_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit("feature.txt", "feature", "feat: add the feature")
            branch.git("revert", "--no-edit", "HEAD")
            branch.hand_over()
        self.assert_refused(build, "is a revert")

    def test_revert_type_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit("feature.txt", "feature", "revert(core): undo the feature")
            branch.hand_over()
        self.assert_refused(build, "is a revert")

    def test_tmp_file_in_landing_commit_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit("docs/.tmp-ai-gen/report.html", "r", "chore: keep a report")
            branch.hand_over()
        self.assert_refused(build, "carry work files")

    def test_state_in_landing_commit_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit(STATE_FILE, STATE, "feat: add the feature")
            branch.hand_over("tmp-agent-wip.json")
        self.assert_refused(build, "carry work files")

    def test_unfinished_handover_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit("feature.txt", "feature", "feat: add the feature")
            branch.hand_over(content=UNFINISHED_STATE)
        self.assert_refused(build, "Handover has not finished")

    def test_do_not_merge_at_tip_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit("feature.txt", "feature", "feat: add the feature")
            branch.commit(STATE_FILE, STATE, "DO-NOT-MERGE: record workflow state")
        self.assert_refused(build, "is marked DO-NOT-MERGE:")

    def test_do_not_merge_below_work_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit(STATE_FILE, STATE, "DO-NOT-MERGE: record workflow state")
            branch.commit("feature.txt", "feature", "feat: add the feature")
        self.assert_refused(build, "is marked DO-NOT-MERGE:")

    def test_do_not_merge_with_real_changes_is_refused(self) -> None:
        def build(branch: Branch) -> None:
            branch.commit("feature.txt", "feature", "feat: add the feature")
            branch.commit("debug.txt", "local only", "DO-NOT-MERGE: keep a debug switch")
            branch.hand_over()
        self.assert_refused(build, "is marked DO-NOT-MERGE:")


class RequestTests(unittest.TestCase):
    """The finish step opens a request only when the branch has none."""

    def publish(self, listed: list[dict]) -> list[tuple[str, ...]]:
        with mock.patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
            spec = importlib.util.spec_from_file_location("integrate_finish", SCRIPTS / "integrate-4-finish.py")
            finish = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(finish)
        calls: list[tuple[str, ...]] = []

        def fake_gh(*arguments: str) -> str:
            calls.append(arguments)
            return json.dumps(listed) if arguments[:2] == ("pr", "list") else ""

        with mock.patch.object(finish, "gh", fake_gh), mock.patch("builtins.print"):
            finish.publish_request("feature/x", "dev")
        return calls[1:]

    @staticmethod
    def request(**changes: object) -> dict:
        return {"number": 7, "isDraft": False, "baseRefName": "dev", "isCrossRepository": False, "url": "u", **changes}

    def test_no_request_opens_one(self) -> None:
        opened = [("pr", "create", "--base", "dev", "--head", "feature/x", "--fill")]
        self.assertEqual(self.publish([]), opened)
        self.assertEqual(self.publish([self.request(isCrossRepository=True)]), opened, "A fork's request was reused.")

    def test_draft_is_retargeted_and_marked_ready(self) -> None:
        calls = self.publish([self.request(isDraft=True, baseRefName="main")])
        self.assertEqual(calls, [("pr", "edit", "7", "--base", "dev"), ("pr", "ready", "7")])

    def test_without_the_cli_no_request_is_reported(self) -> None:
        folders = [folder for folder in os.environ["PATH"].split(os.pathsep) if not shutil.which("gh", path=folder)]
        if not shutil.which("git", path=os.pathsep.join(folders)):
            self.skipTest("git and gh share a folder, so gh cannot be hidden")
        with tempfile.TemporaryDirectory(prefix="integrate-nogh-") as temporary:
            branch = Branch(temporary)
            branch.commit("feature.txt", "feature", "feat: add the feature")
            with mock.patch.dict(os.environ, {"PATH": os.pathsep.join(folders)}):
                code, output = branch.step("integrate-4-finish.py", "--mode", "RebaseMerge", "--base-branch", "dev")
            self.assertEqual(code, 0, output)
            self.assertIn("no request was opened", output)
            self.assertNotIn("Request ready", output)

    def test_ready_request_is_left_alone(self) -> None:
        self.assertEqual(self.publish([self.request()]), [])


if __name__ == "__main__":
    unittest.main()
