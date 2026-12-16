"""Check that .transparent-agent/progress.json follows the flow and the standard."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
CONTROLLER = SCRIPTS / "workflow.py"
WIP_DATA_SKILL = SCRIPTS.parents[1] / "an-dr-ai-use-wip-data"
sys.path.insert(0, str(SCRIPTS))

import progress_file  # noqa: E402

STATE_FILE = ".transparent-agent/extensions/an-dr-agents.json"
TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:00)$")
LINE_FIELDS = ("task", "doneWhen", "agent", "workflow", "step", "details")
LIST_FIELDS = ("waitingFor", "decisions", "reports")


def flow_state(flow: str, phase: str, **fields: object) -> dict:
    return {"flow": flow, "phase": phase, "createdAt": "2026-12-16T10:00:00.1234560Z", **fields}


ITERATIONS = [
    {"id": "a", "number": 1, "scope": "core", "status": "completed"},
    {"id": "b", "number": 2, "scope": "window", "status": "in_progress"},
    {"id": "c", "number": 3, "scope": "docs", "status": "planned"},
]


class FormatTests(unittest.TestCase):
    """The rules of the standard's format 1, for every stage of every flow."""

    def assert_format(self, progress: dict) -> None:
        self.assertEqual(progress["format"], 1)
        for name in ("updatedAt", "startedAt"):
            self.assertRegex(progress[name], TIME)
        texts = [progress[name] for name in LINE_FIELDS if name in progress]
        for name in LIST_FIELDS:
            texts += progress.get(name, [])
        texts += [part["name"] for part in progress["plan"]]
        for text in texts:
            self.assertTrue(text.strip() and "\n" not in text, f"Not one filled line: {text!r}")
        self.assertEqual(progress["state"] == "waiting", bool(progress.get("waitingFor")))
        self.assertIn(progress["state"], ("working", "waiting"))
        self.assertEqual([part["state"] for part in progress["plan"]].count("current"), 1)

    def test_every_stage(self) -> None:
        spec = [*progress_file.BEFORE, *progress_file.STEPS, "SUMMARY", "HANDOVER"]
        stages = {"Vibe": ["BUILD", "VERIFY", "COMMIT", "HANDOVER"], "Spec": spec, "Supervised": spec}
        for flow, phases in stages.items():
            for phase in phases:
                with self.subTest(flow=flow, phase=phase):
                    building = phase in progress_file.STEPS and phase != "BRANCH"
                    increments = [] if flow == "Vibe" or phase in ("INTAKE", "DESIGN") else ITERATIONS
                    state = flow_state(flow, phase, increments=increments, currentIncrementId="b" if building else None)
                    self.assert_format(progress_file.build_progress(state))

    def names(self, state: dict) -> dict:
        return {part["name"]: part["state"] for part in progress_file.build_progress(state)["plan"]}

    def test_plan_holds_the_build_iterations(self) -> None:
        state = flow_state("Spec", "VERIFY", increments=ITERATIONS, currentIncrementId="b")
        self.assertEqual(
            self.names(state),
            {"Request": "done", "Design": "done", "Plan": "done", "core": "done", "window": "current", "docs": "next",
             "Approval": "next", "Handover": "next"},
        )
        self.assertEqual(progress_file.build_progress(state)["step"], "Verify")

    def test_an_approval_ends_the_waiting(self) -> None:
        state = flow_state("Vibe", "HANDOVER")
        self.assertEqual(progress_file.build_progress(state)["waitingFor"], ["Approve the result"])
        self.assertEqual(self.names(state)["Approval"], "current")
        state["approvals"] = [{"gate": "result-approved"}]
        self.assertEqual(progress_file.build_progress(state)["state"], "working")
        self.assertEqual(self.names(state)["Handover"], "current")

    def test_a_step_approval_counts_for_its_own_iteration(self) -> None:
        state = flow_state("Supervised", "VERIFY", increments=ITERATIONS, currentIncrementId="b")
        state["approvals"] = [{"gate": "step-approved", "incrementId": "a"}]
        self.assertEqual(progress_file.build_progress(state)["waitingFor"], ["Approve this build iteration"])

    def test_long_texts_become_one_short_line(self) -> None:
        state = flow_state(
            "Spec",
            "BUILD",
            requirements={"goal": "Add a window,\ne.g. for setup. More detail.", "done": "word " * 100},
            handoff={"decisions": ["Copy\nfiles", " "]},
        )
        progress = progress_file.build_progress(state)
        self.assertEqual(progress["task"], "Add a window, e.g. for setup.")
        self.assertLessEqual(len(progress["doneWhen"]), progress_file.TEXT_LIMIT + 1)
        self.assertEqual(progress["decisions"], ["Copy files"])


class ExtensionTests(unittest.TestCase):
    def test_items_show_what_the_progress_file_does_not(self) -> None:
        notes = [{"kind": "result", "text": f"note {number}"} for number in range(5)]
        state = flow_state(
            "Spec", "BUILD", handoff={"next": ["Write\nthe window"]}, approvals=[{"gate": "design-approved"}], notebook=notes
        )
        self.assertEqual(
            progress_file.extension_items(state),
            ["Next: Write the window", "Approved: design", "Notebook, result: note 2", "Notebook, result: note 3",
             "Notebook, result: note 4"],
        )


class ControllerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Path(tempfile.mkdtemp(prefix="progress-test-"))
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self.file = self.repo / progress_file.FILE
        self.git("init", "-q", "-b", "main")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "--allow-empty", "-m", "i")

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", *arguments], cwd=self.repo, capture_output=True, text=True, check=True).stdout

    def run_workflow(self, *arguments: str, code: int = 0) -> str:
        result = subprocess.run(
            [sys.executable, str(CONTROLLER), *arguments, "--wip-data-skill", str(WIP_DATA_SKILL)],
            cwd=self.repo, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stderr

    def progress(self) -> dict:
        return json.loads(self.file.read_text(encoding="utf-8"))

    def test_follows_the_flow_until_finish(self) -> None:
        self.run_workflow("start", "--flow", "Vibe", "--goal", "Make X")
        self.assertEqual((self.progress()["task"], self.progress()["state"]), ("Make X", "working"))
        self.assertEqual(self.git("status", "--porcelain").split(), ["??", ".transparent-agent/"])

        # Status refreshes the time, and keeps what the standard's script added.
        written = {**self.progress(), "updatedAt": "2026-01-01T00:00:00Z", "agent": "Some Agent"}
        self.file.write_text(json.dumps(written), encoding="utf-8")
        self.run_workflow("status")
        self.assertEqual(self.progress()["agent"], "Some Agent")
        self.assertNotEqual(self.progress()["updatedAt"], "2026-01-01T00:00:00Z")

        self.git("switch", "-q", "-c", "feature/x")
        for _ in range(3):
            self.run_workflow("advance")
        self.run_workflow("approve", "--gate", "result-approved", "--note", "fine")
        self.run_workflow("finish")
        self.assertFalse(self.file.exists(), "finish left the progress file behind.")
        self.assertTrue((self.repo / STATE_FILE).is_file(), "finish removed the state that integration reads.")

    def test_status_removes_a_file_whose_state_is_gone(self) -> None:
        self.run_workflow("start", "--flow", "Spec")
        other = self.file.parent / "extensions" / "other.json"
        other.write_text('{"title": "Other"}', encoding="utf-8")
        (self.repo / STATE_FILE).unlink()
        self.run_workflow("status", code=1)
        self.assertFalse(self.file.exists())
        self.assertTrue(other.is_file(), "Another extension was removed with the progress file.")

    def test_a_running_flow_moves_its_state_from_the_old_place(self) -> None:
        self.run_workflow("start", "--flow", "Spec", "--goal", "Make X")
        old = self.repo / "tmp-agent-wip.json"
        (self.repo / STATE_FILE).replace(old)
        self.run_workflow("status")
        self.assertTrue(old.is_file(), "Status changed the state.")
        self.run_workflow("add-request", "--text", "Make Y")
        self.assertFalse(old.exists())
        state = json.loads((self.repo / STATE_FILE).read_text(encoding="utf-8"))["sections"]["workflow"]
        self.assertEqual((state["requirements"]["goal"], state["requests"][0]["text"]), ("Make X", "Make Y"))

    def test_leaves_the_file_of_other_work(self) -> None:
        self.file.parent.mkdir()
        for text in ('{"format": 1, "task": "Sort photos"}', "not JSON"):
            with self.subTest(text=text):
                self.file.write_text(text, encoding="utf-8")
                (self.repo / STATE_FILE).unlink(missing_ok=True)
                self.assertIn("describes other work", self.run_workflow("start", "--flow", "Spec"))
                self.assertEqual(self.file.read_text(encoding="utf-8"), text)


if __name__ == "__main__":
    unittest.main()
