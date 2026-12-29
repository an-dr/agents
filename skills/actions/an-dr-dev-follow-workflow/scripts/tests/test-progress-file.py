"""Check that a flow is reported through the official transparent-agent skill."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
CONTROLLER = SCRIPTS / "workflow.py"
WIP_DATA_SKILL = SCRIPTS.parents[1] / "an-dr-ai-use-wip-data"
TRANSPARENT_AGENT = SCRIPTS.parents[3] / "external/transparent-agent/plugins/transparent-agent/skills/transparent-agent"
sys.path.insert(0, str(SCRIPTS))

import progress_file  # noqa: E402

STATE_FILE = ".transparent-agent/progress.an-dr-agents.json"
LINE_FIELDS = ("task", "doneWhen", "agent")
LIST_FIELDS = ("waitingFor", "decisions")


def flow_state(flow: str, phase: str, **fields: object) -> dict:
    return {"flow": flow, "phase": phase, "createdAt": "2026-12-16T10:00:00.1234560Z", **fields}


ITERATIONS = [
    {"id": "a", "number": 1, "scope": "core", "status": "completed"},
    {"id": "b", "number": 2, "scope": "window", "status": "in_progress"},
    {"id": "c", "number": 3, "scope": "docs", "status": "planned"},
]


class FormatTests(unittest.TestCase):
    """What every stage of every flow hands to the standard's script."""

    def assert_format(self, progress: dict, flow: list[dict]) -> None:
        texts = [progress[name] for name in LINE_FIELDS if name in progress]
        for name in LIST_FIELDS:
            texts += progress.get(name, [])
        texts += [part["name"] for part in flow]
        for text in texts:
            self.assertTrue(text.strip() and "\n" not in text, f"Not one filled line: {text!r}")
        self.assertEqual(progress["state"] == "waiting", bool(progress.get("waitingFor")))
        self.assertIn(progress["state"], ("working", "waiting"))
        self.assertEqual([part["state"] for part in flow].count("current"), 1)

    def test_every_stage(self) -> None:
        spec = [*progress_file.BEFORE, *progress_file.STEPS, "SUMMARY", "HANDOVER"]
        stages = {"Vibe": ["BUILD", "VERIFY", "COMMIT", "HANDOVER"], "Spec": spec, "Supervised": spec}
        for flow_name, phases in stages.items():
            for phase in phases:
                with self.subTest(flow=flow_name, phase=phase):
                    building = phase in progress_file.STEPS and phase != "BRANCH"
                    increments = [] if flow_name == "Vibe" or phase in ("INTAKE", "DESIGN") else ITERATIONS
                    state = flow_state(flow_name, phase, increments=increments, currentIncrementId="b" if building else None)
                    self.assert_format(progress_file.build_progress(state), progress_file.build_flow(state))

    def flow_states(self, state: dict) -> dict:
        return {part["name"]: part["state"] for part in progress_file.build_flow(state)}

    def test_flow_shows_high_level_stages_and_status(self) -> None:
        state = flow_state("Spec", "VERIFY", increments=ITERATIONS, currentIncrementId="b")
        self.assertEqual(
            self.flow_states(state),
            {"Request": "done", "Design": "done", "Plan": "done", "Build": "current", "Approval": "next", "Handover": "next"},
        )
        build_step = next(step for step in progress_file.build_flow(state) if step["name"] == "Build")
        self.assertEqual(build_step["status"], "Review")

    def test_an_approval_ends_the_waiting(self) -> None:
        state = flow_state("Vibe", "HANDOVER", presented=True)
        self.assertEqual(progress_file.build_progress(state)["waitingFor"], ["Approve the result"])
        self.assertEqual(self.flow_states(state)["Approval"], "current")
        state["approvals"] = [{"gate": "result-approved"}]
        self.assertEqual(progress_file.build_progress(state)["state"], "working")
        self.assertEqual(self.flow_states(state)["Handover"], "current")

    def test_a_step_approval_counts_for_its_own_iteration(self) -> None:
        state = flow_state("Supervised", "VERIFY", increments=ITERATIONS, currentIncrementId="b", presented=True)
        state["approvals"] = [{"gate": "step-approved", "incrementId": "a"}]
        self.assertEqual(progress_file.build_progress(state)["waitingFor"], ["Approve this build iteration"])

    def test_waits_only_for_what_was_presented(self) -> None:
        state = flow_state("Spec", "DESIGN", questions=[{"status": "open", "text": "Which one?"}])
        self.assertEqual(progress_file.build_progress(state)["state"], "working")
        self.assertNotIn("status", progress_file.build_flow(state)[1])
        state["presented"] = True
        self.assertEqual(progress_file.build_progress(state)["waitingFor"], ["Which one?"])
        self.assertNotIn("status", progress_file.build_flow(state)[1], "The extension repeats that the work waits.")

    def test_long_texts_stay_whole_on_one_line(self) -> None:
        state = flow_state(
            "Spec",
            "BUILD",
            requirements={"goal": "Add a window,\ne.g. for setup. More detail.", "done": "word " * 100},
            handoff={"ownDecisions": ["Copy\nfiles", " "]},
        )
        progress = progress_file.build_progress(state)
        self.assertEqual(progress["task"], "Add a window, e.g. for setup. More detail.")
        self.assertEqual(progress["doneWhen"], " ".join(["word"] * 100))
        self.assertEqual(progress["decisions"], ["Copy files"])

    def test_conditions_are_a_list_only_when_there_are_several(self) -> None:
        for done, expected in (
            ("Works", "Works"),
            (["Works"], "Works"),
            (["Works,\nand fast", "Documented", " "], ["Works, and fast", "Documented"]),
        ):
            with self.subTest(done=done):
                state = flow_state("Spec", "BUILD", requirements={"goal": "Add a window", "done": done})
                self.assertEqual(progress_file.build_progress(state)["doneWhen"], expected)


class ExtensionTests(unittest.TestCase):
    def test_items_show_flow_progress_and_metadata(self) -> None:
        state = flow_state(
            "Spec",
            "BUILD",
            increments=ITERATIONS,
            currentIncrementId="b",
            handoff={"next": ["Write\nthe window", "- Test it"], "goal": "Finish it", "done": ["Core"], "openQuestions": ["Which OS?"], "decisions": ["A justfile"], "files": ["app.py"]},
            approvals=[{"gate": "design-approved"}],
            notebook=[{"kind": "result", "text": str(number)} for number in range(9)],
            history=[{"at": f"2026-12-16T10:0{number}:00Z", "detail": f"Step {number}"} for number in range(9)],
            requirements={"goal": "Make X"},
            baseBranch="dev",
            featureBranch="feature/x",
            questions=[{"status": "open", "text": "Which one?"}, {"status": "answered", "text": "Old?", "answer": "Yes"}],
        )
        items = progress_file.extension_items(state)
        self.assertEqual(items[0]["kind"], "flow")
        self.assertEqual(items[0]["label"], "Spec")
        self.assertEqual(items[1], {"kind": "progress", "label": "Build iterations", "done": 1, "total": 3, "text": "window"})
        self.assertEqual(
            items[2:],
            [
                {"label": "Branch", "text": "feature/x onto dev"},
                {"label": "Goal", "text": "Finish it"},
                {"label": "Question", "text": "Which one?"},
                {"label": "Question", "text": "Which OS?"},
                {"label": "Answered", "text": "Old? → Yes"},
                {"label": "Done", "text": "Core"},
                {"label": "Next", "text": "Write the window"},
                {"label": "Next", "text": "Test it"},
                {"label": "User decided", "text": "A justfile"},
                {"label": "Approved", "text": "design"},
                {"label": "File", "text": "app.py"},
                *({"label": "Notebook", "text": f"result: {number}"} for number in range(1, 9)),
                *({"label": "Recent", "text": f"10:0{number} UTC Step {number}"} for number in range(8, 0, -1)),
            ],
        )
        state["presented"] = True
        self.assertNotIn({"label": "Question", "text": "Which one?"}, progress_file.extension_items(state))


class ControllerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Path(tempfile.mkdtemp(prefix="progress-test-"))
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self.file = self.repo / progress_file.FILE
        self.git("init", "-q", "-b", "main")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "--allow-empty", "-m", "i")

    def git(self, *arguments: str) -> str:
        return subprocess.run(["git", *arguments], cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout

    def run_workflow(self, *arguments: str, code: int = 0, agent: str = "Some Agent") -> str:
        result = subprocess.run(
            [sys.executable, str(CONTROLLER), *arguments, "--wip-data-skill", str(WIP_DATA_SKILL),
             "--transparent-agent-skill", str(TRANSPARENT_AGENT), "--agent", agent],
            cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stderr

    def official(self, *arguments: str) -> str:
        script = TRANSPARENT_AGENT / "scripts/transparent_agent.py"
        result = subprocess.run([sys.executable, str(script), *arguments], cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def extension(self) -> dict:
        return json.loads((self.repo / STATE_FILE).read_text(encoding="utf-8"))

    def progress(self) -> dict:
        return json.loads(self.file.read_text(encoding="utf-8"))

    def plan(self) -> list[tuple]:
        return [(part["name"], part["state"], part.get("status")) for part in self.progress()["plan"]]

    def test_the_controller_reports_the_plan_until_finish(self) -> None:
        self.run_workflow("start", "--flow", "Vibe", "--goal", "Make X", "--plan", "Implement A", "- Test A")
        self.assertEqual(self.progress()["agent"], "Some Agent")
        self.assertEqual((self.progress()["task"], self.progress()["state"]), ("Make X", "working"))
        ending = [
            ("Request the final approval", "next", None),
            ("[TBD: The changes you ask for after seeing the result.]", "next", None),
            ("Clean up and hand over the work", "next", None),
        ]
        verify = ("Verify and commit the result", "next", None)
        self.assertEqual(self.plan(), [("Implement A", "current", None), ("Test A", "next", None), verify, *ending])
        self.assertEqual(self.git("status", "--porcelain").split(), ["??", ".transparent-agent/"])

        self.run_workflow("set-step", "--status", "Testing", "--text", "Runs it")
        self.assertEqual((self.plan()[0], self.progress()["step"]), (("Implement A", "current", "Testing"), "Runs it"))
        self.run_workflow("next-step")
        self.assertNotIn("step", self.progress())
        self.run_workflow("set-plan", "--items", "Test A", "Implement B")
        written = {**self.progress(), "updatedAt": "2026-01-01T00:00:00Z"}
        self.file.write_text(json.dumps(written), encoding="utf-8")
        self.run_workflow("status")
        self.assertEqual(self.progress()["agent"], "Some Agent")
        expected = [("Implement A", "done", None), ("Test A", "current", None), ("Implement B", "next", None)]
        self.assertEqual(self.plan(), [*expected, verify, *ending])
        self.assertNotEqual(self.progress()["updatedAt"], "2026-01-01T00:00:00Z")

        self.git("switch", "-q", "-c", "feature/x")
        for _ in range(3):
            self.run_workflow("advance")
        self.assertEqual(self.plan(), [expected[0], (verify[0], "done", None), *expected[1:], *ending])
        self.run_workflow("next-step")
        self.run_workflow("next-step")
        self.assertEqual([name for name, state, _ in self.plan() if state == "current"], ["Request the final approval"])
        self.run_workflow("status", agent="Another Agent")
        self.assertEqual(self.progress()["agent"], "Another Agent")
        self.run_workflow("approve", "--gate", "result-approved", "--note", "fine")
        self.assertEqual([name for name, state, _ in self.plan() if state != "done"], ["Clean up and hand over the work"])
        self.run_workflow("finish")
        self.assertEqual({state for _, state, _ in self.plan()}, {"done"})
        self.assertEqual(self.progress()["state"], "finished", "finish did not mark the progress file finished.")
        self.assertIn("finishedAt", self.progress(), "finish did not record finishedAt.")
        flow = self.extension()["items"][0]
        self.assertEqual([part["state"] for part in flow["steps"]], ["done"] * len(flow["steps"]), "finish left a stage unfinished in the flow.")
        self.assertIn("No problems", self.official("check"))
        self.assertTrue((self.repo / STATE_FILE).is_file(), "finish removed the state that integration reads.")

    def test_the_official_check_passes_at_every_stage(self) -> None:
        """Through the flow with the most approvals, and back to a finished part."""
        def passed(state: str, current_stage: str) -> None:
            self.assertIn("No problems", self.official("check"))
            progress = self.progress()
            self.assertEqual(progress["state"], state)
            self.assertEqual(progress["extensions"], ["an-dr-agents"])
            flow = self.extension()["items"][0]
            self.assertEqual(flow["kind"], "flow")
            self.assertEqual([part["name"] for part in flow["steps"] if part["state"] == "current"], [current_stage])

        self.run_workflow("start", "--flow", "Supervised", "--goal", "Make X", "--done", "X works", "--plan", "Plan it")
        self.run_workflow("present")
        passed("waiting", "Request")
        for field in ("constraints", "outOfScope"):
            self.run_workflow("set-requirement", "--field", field, "--value", "None")
        self.run_workflow("add-request", "--text", "Make X")
        self.run_workflow("approve", "--gate", "scope-approved", "--note", "ok")
        passed("working", "Request")
        self.run_workflow("advance")
        passed("working", "Design")
        proposal = self.repo / ".tmp-ai-gen/change-proposal/change-proposal-2026-12-26_18-00.html"
        proposal.parent.mkdir(parents=True, exist_ok=True)
        proposal.write_text("<!doctype html><title>Proposal</title>", encoding="utf-8")
        self.run_workflow("present", "--proposal", ".tmp-ai-gen/change-proposal/change-proposal-2026-12-26_18-00.html")
        passed("waiting", "Design")
        self.run_workflow("set-handoff", "--handoff-field", "goal", "--items", "Make X")
        passed("waiting", "Design")
        self.run_workflow("set-step", "--text", "Reworks the design")
        passed("working", "Design")
        self.run_workflow("approve", "--gate", "design-approved", "--note", "ok")
        self.run_workflow("advance")
        self.run_workflow("add-increment", "--scope", "core", "--description", "The core")
        self.run_workflow("add-increment", "--scope", "window", "--description", "The window")
        self.run_workflow("present")
        passed("waiting", "Plan")
        self.run_workflow("set-handoff", "--handoff-field", "next", "--items", "Build it")
        self.run_workflow("approve", "--gate", "plan-approved", "--note", "ok")
        self.assertEqual(
            [item for item in self.extension()["items"][1:] if item.get("label") != "Recent"],
            [
                {"kind": "progress", "label": "Build iterations", "done": 0, "total": 2},
                {"label": "Branch", "text": "none yet, starts from main"},
                {"label": "Next", "text": "Build it"},
                *({"label": "Approved", "text": name} for name in ("scope", "design", "plan")),
                {"label": "Proposal", "text": ".tmp-ai-gen/change-proposal/change-proposal-2026-12-26_18-00.html"},
            ],
        )
        self.run_workflow("advance")
        passed("working", "Build")
        self.assertIn("Nothing in BRANCH waits", self.run_workflow("present", code=1))
        self.run_workflow("next-step")
        self.git("switch", "-q", "-c", "feature/x")
        for _ in range(3):
            self.run_workflow("advance")
        self.run_workflow("present")
        passed("waiting", "Build")
        self.run_workflow("return-to-build")
        passed("working", "Build")
        build_step = next(step for step in self.extension()["items"][0]["steps"] if step["name"] == "Build")
        self.assertEqual(build_step["status"], "Implementation")

    def test_done_conditions_reach_the_progress_file(self) -> None:
        self.run_workflow("start", "--flow", "Spec", "--goal", "Make X", "--done", "X works", "X is documented", "--plan", "Plan it")
        self.assertEqual(self.progress()["doneWhen"], ["X works", "X is documented"])
        self.run_workflow("set-requirement", "--field", "done", "--items", "X works", "X is <fast>")
        self.assertEqual(self.progress()["doneWhen"], ["X works", "X is <fast>"])
        self.assertIn("No problems", self.official("check"))
        self.run_workflow("set-requirement", "--field", "done", "--value", "X works")
        self.assertEqual(self.progress()["doneWhen"], "X works")

    def test_only_the_done_fact_takes_several_entries(self) -> None:
        self.run_workflow("start", "--flow", "Spec", "--plan", "Plan it")
        for arguments in (("goal", "--items", "A", "B"), ("done", "--items", "A", "--value", "B"), ("done", "--items", " ")):
            with self.subTest(arguments=arguments):
                self.run_workflow("set-requirement", "--field", *arguments, code=1)

    def test_only_own_decisions_are_reported(self) -> None:
        self.run_workflow("start", "--flow", "Spec", "--plan", "Plan it")
        self.run_workflow("set-handoff", "--handoff-field", "ownDecisions", "--items", "Copy | Keep both")
        self.run_workflow("set-handoff", "--handoff-field", "decisions", "--items", "The user wants a justfile")
        self.assertEqual(progress_file.decision_texts(self.progress()["decisions"]), ["Copy", "Keep both"])
        self.run_workflow("set-handoff", "--handoff-field", "ownDecisions", "--items", "Move")
        self.assertEqual(progress_file.decision_texts(self.progress()["decisions"]), ["Move"])
        self.assertIn({"label": "User decided", "text": "The user wants a justfile"}, self.extension()["items"])

    def test_the_page_of_an_older_controller_is_removed(self) -> None:
        page = self.repo / "tmp-agent-progress.html"
        page.write_text("old", encoding="utf-8")
        self.run_workflow("start", "--flow", "Spec", "--plan", "Plan it")
        self.assertFalse(page.exists())

    def test_another_machine_tells_the_same_from_the_state(self) -> None:
        self.run_workflow("start", "--flow", "Spec", "--goal", "Make X", "--plan", "Plan it")
        self.run_workflow("add-question", "--text", "Which one?")
        self.run_workflow("set-step", "--status", "Analysis", "--text", "Reads the code")
        self.run_workflow("present")
        self.run_workflow("set-handoff", "--handoff-field", "ownDecisions", "--items", "Copy")
        before, state = self.progress(), (self.repo / STATE_FILE).read_bytes()
        self.file.unlink()
        self.run_workflow("status")
        after = self.progress()
        for progress in (before, after):
            for name in ("updatedAt", "startedAt", "stepSince"):
                progress.pop(name)
            progress["decisions"] = progress_file.decision_texts(progress.get("decisions", []))
        self.assertEqual(after, before)
        self.assertEqual((self.repo / STATE_FILE).read_bytes(), state, "Status changed the committed state.")

    def test_a_missing_skill_stops_with_how_to_install_it(self) -> None:
        result = subprocess.run(
            [sys.executable, str(CONTROLLER), "start", "--flow", "Vibe", "--plan", "Plan it", "--wip-data-skill", str(WIP_DATA_SKILL),
             "--transparent-agent-skill", str(self.repo / "gone"), "--agent", "Some Agent"],
            cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("scripts/install.py", result.stderr)
        self.assertFalse((self.repo / STATE_FILE).exists())

    def test_status_ends_the_report_when_the_state_is_gone(self) -> None:
        self.run_workflow("start", "--flow", "Spec", "--plan", "Plan it")
        kept = self.file.parent / "progress.other.json"
        kept.write_text('{"title": "Other", "keep": true}', encoding="utf-8")
        (self.repo / STATE_FILE).unlink()
        self.run_workflow("status", code=1)
        self.assertEqual(self.progress()["state"], "finished", "The report was deleted without asking the user, or still runs.")
        self.assertEqual(self.plan()[0][:2], ("Plan it", "next"), "Work that was given up shows as done.")
        self.assertTrue(kept.is_file(), "An extension its owner keeps was removed.")

    def test_a_running_flow_moves_its_state_from_the_old_place(self) -> None:
        self.run_workflow("start", "--flow", "Spec", "--goal", "Make X", "--plan", "Plan it")
        old = self.repo / "tmp-agent-wip.json"
        (self.repo / STATE_FILE).replace(old)
        self.file.unlink()
        self.run_workflow("status")
        self.assertTrue(old.is_file(), "Status changed the state.")
        self.assertFalse((self.repo / STATE_FILE).exists())
        self.run_workflow("add-request", "--text", "Make Y")
        self.assertFalse(old.exists())
        state = self.extension()["sections"]["workflow"]
        self.assertEqual((state["requirements"]["goal"], state["requests"][0]["text"]), ("Make X", "Make Y"))
        self.assertIn("No problems", self.official("check"))

    def test_leaves_the_file_of_other_work(self) -> None:
        self.file.parent.mkdir()
        for text in ('{"format": 1, "task": "Sort photos"}', "not JSON"):
            with self.subTest(text=text):
                self.file.write_text(text, encoding="utf-8")
                (self.repo / STATE_FILE).unlink(missing_ok=True)
                self.assertIn("describes other work", self.run_workflow("start", "--flow", "Spec", "--plan", "Plan it"))
                self.assertEqual(self.file.read_text(encoding="utf-8"), text)

    def test_finished_work_of_others_moves_to_the_history(self) -> None:
        self.official("start", "--no-section", "--agent", "Other", "--task", "Sort photos")
        self.official("finish", "--agent", "Other")
        self.assertEqual(self.run_workflow("start", "--flow", "Spec", "--goal", "Make X", "--plan", "Plan it"), "")
        self.assertEqual(self.progress()["task"], "Make X")
        self.assertIn("Sort photos", self.official("history"))

    def test_finish_shows_the_steps_that_were_left(self) -> None:
        self.run_workflow("start", "--flow", "Vibe", "--goal", "Make X", "--plan", "Implement A", "Test A")
        self.git("switch", "-q", "-c", "feature/x")
        for _ in range(3):
            self.run_workflow("advance")
        self.run_workflow("approve", "--gate", "result-approved", "--note", "fine")
        self.assertEqual(self.run_workflow("finish"), "")
        self.assertEqual(self.progress()["state"], "finished")
        self.assertEqual([name for name, state, _ in self.plan() if state != "done"], ["Implement A", "Test A"])

    def test_every_command_needs_the_name_of_the_agent(self) -> None:
        result = subprocess.run(
            [sys.executable, str(CONTROLLER), "status", "--wip-data-skill", str(WIP_DATA_SKILL), "--transparent-agent-skill", str(TRANSPARENT_AGENT)],
            cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--agent", result.stderr)

    def test_only_the_tested_version_of_the_standard_is_accepted(self) -> None:
        fake_root = Path(tempfile.mkdtemp(prefix="fake-ta-skill-"))
        self.addCleanup(shutil.rmtree, fake_root, ignore_errors=True)
        fake_skill = fake_root / "transparent-agent"
        (fake_skill / "scripts").mkdir(parents=True)
        (fake_skill / "scripts" / "transparent_agent.py").write_text("", encoding="utf-8")

        for version in ("0.10.0", "0.10.3"):
            (fake_skill / "SKILL.md").write_text(f'---\nmetadata:\n  spec-version: "{version}"\n---\n', encoding="utf-8")
            progress_file.check_spec_version(fake_skill)

        for bad_md, expected in (
            ("---\nmetadata:\n  version: \"1.0.0\"\n---\n", "does not declare spec-version"),
            ("---\nmetadata:\n  spec-version: \"0.9.0\"\n---\n", "implements spec 0.9.0"),
            ("---\nmetadata:\n  spec-version: \"1.0.0\"\n---\n", "implements spec 1.0.0"),
            ("---\nmetadata:\n  spec-version: \"0.11.0\"\n---\n", "implements spec 0.11.0"),
        ):
            with self.subTest(expected=expected):
                (fake_skill / "SKILL.md").write_text(bad_md, encoding="utf-8")
                with self.assertRaises(progress_file.ProgressFileError) as ctx:
                    progress_file.check_spec_version(fake_skill)
                self.assertIn(expected, str(ctx.exception))

        (fake_skill / "SKILL.md").write_text('---\nmetadata:\n  spec-version: "0.9.0"\n---\n', encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(CONTROLLER), "start", "--flow", "Vibe", "--plan", "Plan it", "--wip-data-skill", str(WIP_DATA_SKILL),
             "--transparent-agent-skill", str(fake_skill), "--agent", "Some Agent"],
            cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("implements spec 0.9.0", result.stderr)


if __name__ == "__main__":
    unittest.main()
