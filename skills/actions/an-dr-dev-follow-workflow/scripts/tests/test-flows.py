"""Run the controller through each flow's gates in a throwaway repository."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CONTROLLER = Path(__file__).resolve().parents[1] / "workflow.py"
WIP_DATA_SKILL = Path(__file__).resolve().parents[3] / "an-dr-ai-use-wip-data"
TRANSPARENT_AGENT = Path(__file__).resolve().parents[5] / "external/transparent-agent/plugins/transparent-agent/skills/transparent-agent"

STATE_FILE = ".transparent-agent/progress.an-dr-agents.json"


REQUEST = "Agree on the request"
DESIGN = "Design the solution and get it approved"
SPLIT = "Split the work into build iterations"
TBD_ITERATIONS = "[TBD: The build iterations that deliver the approved design.]"
VERIFY = "Verify and commit the result"
APPROVAL = "Request the final approval"
TBD_CHANGES = "[TBD: The changes you ask for after seeing the result.]"
HANDOVER = "Clean up and hand over the work"


class FlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Path(tempfile.mkdtemp(prefix="wf-test-"))
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        (self.repo / "README.md").write_text("test\n", encoding="utf-8")
        self.git("add", "README.md")
        self.git("commit", "-q", "-m", "chore: initial")

    def git(self, *arguments: str) -> str:
        result = subprocess.run(["git", *arguments], cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        return result.stdout.strip()

    def run_workflow(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(CONTROLLER), *arguments, "--wip-data-skill", str(WIP_DATA_SKILL),
             "--transparent-agent-skill", str(TRANSPARENT_AGENT), "--agent", "Some Agent"],
            cwd=self.repo,
            capture_output=True,
            text=True, encoding="utf-8", errors="replace",
            check=False,
        )

    def output(self, result: subprocess.CompletedProcess[str]) -> str:
        return result.stdout + result.stderr

    def assert_pass(self, name: str, *arguments: str) -> None:
        result = self.run_workflow(*arguments)
        self.assertEqual(result.returncode, 0, f"{name} failed: {self.output(result)}")

    def assert_fail(self, name: str, arguments: tuple[str, ...], pattern: str) -> None:
        result = self.run_workflow(*arguments)
        self.assertNotEqual(result.returncode, 0, f"{name} should have failed.")
        self.assertRegex(self.output(result), pattern, f"{name} failed for the wrong reason: {self.output(result)}")

    # The test inspects and edits the state file as the user would see it.
    def state(self) -> dict:
        data = json.loads((self.repo / STATE_FILE).read_text(encoding="utf-8-sig"))
        return data["sections"]["workflow"]

    def set_state(self, state: dict) -> None:
        path = self.repo / STATE_FILE
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        data["sections"]["workflow"] = state
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def set_intake(self) -> None:
        self.assert_pass("add-request", "add-request", "--text", "Make X")
        for field in ("goal", "constraints", "done", "outOfScope"):
            self.assert_pass(f"set {field}", "set-requirement", "--field", field, "--value", f"{field} text")

    def write_proposal(self, relative: str = ".tmp-ai-gen/change-proposal/change-proposal-2026-12-26_18-00.html") -> str:
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        (self.repo / ".tmp-ai-gen" / ".gitignore").write_text("*\n", encoding="utf-8")
        path.write_text("<!doctype html><title>Proposal</title>", encoding="utf-8")
        return relative

    def complete_increment(self) -> None:
        self.assert_pass("docs->build", "advance")
        self.assert_pass("build->verify", "advance")

    # Spec: the design approved, the plan the agent's, agent-verified
    # iterations, the result approved, then finish removes the state.
    def test_spec_with_handover(self) -> None:
        self.assert_pass("spec start", "start", "--flow", "Spec", "--plan", "Plan the work")
        self.assertTrue((self.repo / STATE_FILE).is_file(), "State is not in its file.")
        self.assertFalse((self.repo / ".progress").exists(), "A .progress folder was created.")
        self.set_intake()
        self.assert_fail("spec has no scope gate", ("approve", "--gate", "scope-approved", "--note", "x"), "no approval gate")
        self.assert_pass("spec intake->design", "advance")
        self.assert_fail("spec design needs approval", ("advance",), "design-approved")
        self.assert_pass("spec add question", "add-question", "--text", "Which API?")
        self.assert_fail("questions block design", ("approve", "--gate", "design-approved", "--note", "ok"), "still open")
        self.assert_pass("spec answer", "answer-question", "--number", "1", "--answer", "REST")
        self.assert_fail("present without proposal", ("present",), "change-proposal HTML report")
        self.assert_fail("design-approved without proposal", ("approve", "--gate", "design-approved", "--note", "looks right"), "change-proposal HTML report")
        proposal = self.write_proposal()
        self.assert_fail("proposal outside .tmp-ai-gen", ("present", "--proposal", "README.md"), "under .tmp-ai-gen/")
        self.assert_pass("spec present with proposal", "present", "--proposal", proposal)
        self.assertEqual(self.state()["proposalReport"], proposal)
        self.assert_pass("spec design approved", "approve", "--gate", "design-approved", "--note", "looks right")
        self.assert_pass("spec design->split", "advance")
        self.assert_fail("spec has no plan gate", ("approve", "--gate", "plan-approved", "--note", "x"), "no approval gate")
        self.assert_pass("spec add increment", "add-increment", "--scope", "core", "--description", "does X")
        self.assert_pass("spec split->branch", "advance")
        self.assert_pass("spec planning done", "next-step")
        self.assert_fail("spec branch refuses base", ("advance",), "feature branch")
        self.git("switch", "-q", "-c", "feature/x")
        self.assert_pass("spec branch->docs", "advance")
        self.complete_increment()
        self.assert_fail("spec has no step gate", ("approve", "--gate", "step-approved", "--note", "x"), "no approval gate")
        self.assert_pass("spec verify->commit", "advance")
        (self.repo / "x.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "x.txt", STATE_FILE)
        self.git("commit", "-q", "-m", "feat: x")
        self.assert_pass("spec commit->summary", "advance")
        self.assert_fail("spec summary needs result", ("advance",), "result-approved")
        self.assert_fail("spec has no integrate gate", ("approve", "--gate", "integrate", "--note", "x"), "integrate")
        # A Spec-driven approval given at the retired FINAL_REVIEW still counts
        # once the state resumes at SUMMARY: a gate names its phase.
        legacy = self.state()
        legacy["flow"], legacy["phase"] = "SpecDriven", "FINAL_REVIEW"
        legacy["approvals"] = [{"gate": "accept", "phase": "FINAL_REVIEW", "note": "approve", "approvedAt": legacy["createdAt"]}]
        self.set_state(legacy)
        self.assert_pass("spec summary->handover on a migrated approval", "advance")
        # A state written at the retired INTEGRATE phase resumes at HANDOVER.
        legacy = self.state()
        legacy["phase"] = "INTEGRATE"
        self.set_state(legacy)
        result = self.run_workflow("status")
        if result.returncode != 0 or not re.search(r"HANDOVER \| current", self.output(result)):
            self.fail(f"INTEGRATE did not resume as HANDOVER: {self.output(result)}")
        self.assert_fail("finish refuses work file in commit", ("finish",), "still carry work files")
        self.git("reset", "--quiet", "--soft", "HEAD~1")
        self.git("reset", "--quiet", "HEAD", "--", STATE_FILE)
        self.git("commit", "-q", "-m", "feat: x")
        self.git("add", "-f", "--", STATE_FILE)
        self.git("commit", "-q", "-m", "DO-NOT-MERGE: checkpoint")
        self.assert_fail("finish refuses DO-NOT-MERGE commit", ("finish",), "is marked DO-NOT-MERGE:")
        self.git("reset", "--quiet", "--mixed", "HEAD~1")
        self.assert_pass("spec finish", "finish")
        state = self.state()
        self.assertTrue(state.get("finishedAt"), "finish did not mark the state handed over.")
        self.assertEqual(state["baseBranch"], "main", "The handed-over state lost its base.")
        self.assertEqual(self.git("config", "--get", "branch.feature/x.an-dr-base"), "main")

    def reach_spec_summary(self) -> None:
        self.assert_pass("start", "start", "--flow", "Spec", "--plan", "Plan the work")
        self.set_intake()
        self.assert_pass("intake->design", "advance")
        self.assert_pass("present proposal", "present", "--proposal", self.write_proposal())
        self.assert_pass("design approved", "approve", "--gate", "design-approved", "--note", "yes")
        self.assert_pass("design->split", "advance")
        self.assert_pass("add increment", "add-increment", "--scope", "core", "--description", "does X")
        self.assert_pass("planning done", "next-step")
        self.assert_pass("split->branch", "advance")
        self.git("switch", "-q", "-c", "feature/x")
        self.assert_pass("branch->docs", "advance")
        self.complete_increment()
        self.assert_pass("verify->commit", "advance")
        (self.repo / "x.txt").write_text("x\n", encoding="utf-8")
        self.git("add", "x.txt", STATE_FILE)
        self.git("commit", "-q", "-m", "feat: x")
        self.assert_pass("commit->summary", "advance")

    # More work after SUMMARY goes on the same work branch: SPLIT starts the
    # next iteration's DOCS instead of asking for a new branch.
    def test_more_work_after_summary_skips_branch(self) -> None:
        self.reach_spec_summary()
        self.assert_pass("more work", "add-increment", "--scope", "more", "--description", "does Y")
        self.assertEqual(self.state()["phase"], "SPLIT")
        self.assert_pass("split->docs on the work branch", "advance")
        state = self.state()
        self.assertEqual((state["phase"], state["featureBranch"]), ("DOCS", "feature/x"))
        self.assertEqual([i["status"] for i in state["increments"]], ["completed", "in_progress"])

    # set-branch repairs recorded branches: a work branch equal to the base
    # deadlocked BRANCH, and status names the problem and the command.
    def test_set_branch_reassigns_work_and_base(self) -> None:
        self.reach_spec_summary()
        state = self.state()
        state["featureBranch"] = "main"
        self.set_state(state)
        status = self.output(self.run_workflow("status"))
        self.assertIn("The work branch and the base are both 'main'", status)
        self.assert_fail("needs an argument", ("set-branch",), "-Work, -Base")
        self.assert_fail("unknown branch", ("set-branch", "--work", "nope"), "exists neither")
        self.assert_fail("must differ", ("set-branch", "--work", "main"), "must differ")
        self.git("branch", "dev", "main")
        self.assert_pass("reassign both", "set-branch", "--work", "feature/x", "--base", "dev")
        state = self.state()
        self.assertEqual((state["featureBranch"], state["baseBranch"]), ("feature/x", "dev"))
        self.assertEqual(state["baseCommit"], self.git("merge-base", "dev", "feature/x"))
        self.assertIn("set-branch", json.dumps(state["history"]))
        self.assert_fail("nothing to change", ("set-branch", "--base", "dev"), "Nothing to change")
        self.assertIn("Work branch: feature/x", self.output(self.run_workflow("status")))

    # Supervised: scope, design, plan, and each build iteration approved.
    def test_supervised(self) -> None:
        self.assert_pass("supervised start", "start", "--flow", "Supervised", "--plan", "Plan the work")
        self.set_intake()
        self.assert_fail("supervised intake needs gate", ("advance",), "scope-approved")
        self.assert_pass("supervised scope", "approve", "--gate", "scope-approved", "--note", "that's all")
        self.assert_pass("supervised intake->design", "advance")
        self.assert_fail("supervised design needs gate", ("advance",), "design-approved")
        self.assert_pass("supervised present proposal", "present", "--proposal", self.write_proposal())
        self.assert_pass("supervised design", "approve", "--gate", "design-approved", "--note", "yes")
        self.assert_pass("supervised design->split", "advance")
        self.assert_pass("supervised add increment", "add-increment", "--scope", "core", "--description", "does X")
        self.assert_fail("supervised plan needs gate", ("advance",), "plan-approved")
        self.assert_pass("supervised plan", "approve", "--gate", "plan-approved", "--note", "go")
        self.assert_pass("supervised planning done", "next-step")
        self.assert_pass("supervised split->branch", "advance")
        self.git("switch", "-q", "-c", "feature/x")
        self.assert_pass("supervised branch->docs", "advance")
        self.complete_increment()
        self.assert_fail("supervised verify needs gate", ("advance",), "step-approved")

    # Retired flows: Detailed Auto and Spec-driven resume as Spec, Quick is refused.
    def test_retired_flows(self) -> None:
        self.assert_pass("legacy start", "start", "--flow", "Spec", "--plan", "Plan the work")
        state = self.state()
        for old in ("DetailedAuto", "SpecDriven"):
            state["flow"] = old
            state["approvals"] = [{"gate": "implement", "phase": "SPLIT", "note": "go", "approvedAt": state["createdAt"]}]
            self.set_state(state)
            result = self.run_workflow("status")
            if result.returncode != 0 or "Spec" not in self.output(result):
                self.fail(f"{old} did not resume as Spec: {self.output(result)}")
        state["flow"] = "Quick"
        self.set_state(state)
        self.assert_fail("quick refused", ("status",), "retired Quick flow")

    # Vibe: one gate, the result approved at HANDOVER, then finish.
    def test_vibe(self) -> None:
        self.git("switch", "-q", "-c", "dev")
        self.assert_pass("vibe start", "start", "--flow", "Vibe", "--plan", "Make X", "Test X")
        state = self.state()
        if state["phase"] != "BUILD" or state["baseBranch"] != "dev":
            self.fail(f"Vibe did not start at BUILD from dev: {state['phase']} {state['baseBranch']}")
        self.git("switch", "-q", "-c", "feature/x")
        self.assert_pass("vibe handoff goal", "set-handoff", "--handoff-field", "goal", "--items", "Make X")
        self.assert_pass("vibe handoff next", "set-handoff", "--handoff-field", "next", "--items", "one | two")
        self.assert_fail("vibe has no design gate", ("approve", "--gate", "design-approved", "--note", "x"), "only gate is result-approved")
        self.assert_fail("vibe result only at handover", ("approve", "--gate", "result-approved", "--note", "x"), "only gate is result-approved")
        self.assert_fail("vibe has no increments", ("add-increment", "--scope", "a", "--description", "b"), "no requests or increments")
        self.assert_pass("note hypothesis", "add-note", "--kind", "hypothesis", "--text", "X fails on empty input")
        self.assert_pass("note result", "add-note", "--kind", "result", "--number", "1", "--text", "confirmed", "--items", "abc123")
        self.assert_fail("correction needs target", ("add-note", "--kind", "correction", "--text", "y"), "must name the entry")
        self.assert_fail("correction of missing entry", ("add-note", "--kind", "correction", "--number", "9", "--text", "y"), "No notebook entry #9")
        self.assert_fail("number only for linked kinds", ("add-note", "--kind", "decision", "--number", "1", "--text", "y"), "applies only")
        self.assert_pass("note correction", "add-note", "--kind", "correction", "--number", "2", "--text", "only on Windows")
        notebook = self.state()["notebook"]
        self.assertEqual([entry["number"] for entry in notebook], [1, 2, 3], "The notebook did not append in order.")
        self.assertEqual((notebook[1]["tests"], notebook[1]["evidence"], notebook[2]["corrects"]), (1, ["abc123"], 2))
        self.assertEqual(notebook[0]["text"], "X fails on empty input", "An earlier entry changed.")
        self.assert_pass("vibe build->verify", "advance")
        self.assert_pass("vibe verify->commit", "advance")
        self.assert_pass("vibe redo", "return-to-build")
        for number in range(1, 4):
            self.assert_pass(f"vibe advance {number}", "advance")
        self.assert_fail("vibe handover is last", ("advance",), "HANDOVER is the last stage")
        self.assert_fail("vibe finish needs approval", ("finish",), "approve the built result")
        self.assert_pass("vibe result approved", "approve", "--gate", "result-approved", "--note", "ran it, fine")
        state = self.state()
        self.assertEqual(state["featureBranch"], "feature/x", f"Vibe did not record its branch: {state['featureBranch']}")
        self.assertEqual(len(state["handoff"]["next"]), 2, "The handoff list was not stored.")
        self.assertEqual(self.git("status", "--porcelain").split(), ["??", ".transparent-agent/"], "The flow left other files.")
        self.assert_fail("vibe does not switch", ("switch-flow", "--flow", "Supervised"), "Vibe does not switch")
        self.assert_pass("vibe finish", "finish")
        state = self.state()
        self.assertTrue(state.get("finishedAt"), "Vibe finish did not mark the state handed over.")
        self.assertEqual(state["baseBranch"], "dev", "The handed-over state lost its base.")
        self.assert_fail("notebook closed at handover", ("add-note", "--kind", "decision", "--text", "y"), "notebook is closed")
        self.assertEqual(
            self.whole_plan(),
            [(VERIFY, "done"), (APPROVAL, "done"), (HANDOVER, "done"), ("Make X", "current"), ("Test X", "next")],
            "finish must complete the mandatory steps and leave the agent's unfinished ones visible.",
        )
        self.assert_pass("vibe redo after handover", "return-to-build")
        self.assertIsNone(self.state().get("finishedAt"), "A redo did not reopen the work.")
        self.assertIn("Returned from HANDOVER to BUILD.", json.dumps(self.state()["history"]))

    def whole_plan(self) -> list[tuple[str, str]]:
        return [(step["name"], step["state"]) for step in self.state()["plan"]]

    def plan(self) -> list[tuple[str, str]]:
        """The agent's steps and the build iterations, without the mandatory steps."""
        return [(step["name"], step["state"]) for step in self.state()["plan"] if not step.get("stage")]

    # The plan shows the whole flow from its start to its handover.
    def test_mandatory_steps_are_always_in_the_plan(self) -> None:
        self.assert_pass("start", "start", "--flow", "Spec", "--plan", "Analyse the code")
        self.assertEqual(self.whole_plan(), [
            ("Analyse the code", "current"), (REQUEST, "next"), (DESIGN, "next"), (SPLIT, "next"), (TBD_ITERATIONS, "next"),
            (APPROVAL, "next"), (TBD_CHANGES, "next"), (HANDOVER, "next"),
        ])
        self.set_intake()
        self.assert_pass("analysed", "next-step")
        self.assert_fail("a mandatory step ends with its stage", ("next-step",), "is a mandatory step of the flow")
        self.assert_pass("intake->design", "advance")
        self.assertEqual(self.whole_plan()[:3], [("Analyse the code", "done"), (REQUEST, "done"), (DESIGN, "current")])
        self.assert_pass("present proposal", "present", "--proposal", self.write_proposal())
        self.assert_pass("approve", "approve", "--gate", "design-approved", "--note", "yes")
        self.assert_pass("design->split", "advance")
        self.assert_pass("add", "add-increment", "--scope", "core", "--description", "does X")
        self.assertEqual(self.whole_plan()[3:], [
            (SPLIT, "current"), ("core: does X", "next"), (APPROVAL, "next"), (TBD_CHANGES, "next"), (HANDOVER, "next"),
        ])

    def test_plan_is_not_done_before_the_handover(self) -> None:
        self.reach_spec_summary()
        ending = [("core: does X", "done"), (APPROVAL, "current"), (TBD_CHANGES, "next"), (HANDOVER, "next")]
        self.assertEqual(
            self.whole_plan(), [(REQUEST, "done"), (DESIGN, "done"), ("Plan the work", "done"), (SPLIT, "done"), *ending]
        )
        # A flow from before the mandatory steps were kept gets them ahead of its iterations.
        state = self.state()
        state["plan"] = [step for step in state["plan"] if not step.get("stage")]
        self.set_state(state)
        self.assertIn(f"Current step: {APPROVAL} (5 of 8 done)", self.output(self.run_workflow("status")))
        self.assert_pass("saves it", "add-note", "--kind", "decision", "--text", "x")
        self.assertEqual(
            self.whole_plan(), [("Plan the work", "done"), (REQUEST, "done"), (DESIGN, "done"), (SPLIT, "done"), *ending]
        )
        self.assert_pass("more work", "add-increment", "--scope", "more", "--description", "does Y")
        self.assertEqual(self.whole_plan()[4:], [
            (SPLIT, "current"), ("more: does Y", "next"), (APPROVAL, "next"), (TBD_CHANGES, "next"), (HANDOVER, "next"),
        ])
        self.assert_pass("dropped again", "remove-increment", "--number", "2")

    def test_result_approval_leaves_only_the_handover(self) -> None:
        self.reach_spec_summary()
        self.assert_pass("approve", "approve", "--gate", "result-approved", "--note", "fine")
        self.assertEqual(self.whole_plan()[-2:], [(APPROVAL, "done"), (HANDOVER, "current")])

    def test_start_needs_a_plan(self) -> None:
        self.assert_fail("start without a plan", ("start", "--flow", "Spec"), "--plan is required")
        self.assert_fail("start with a blank plan", ("start", "--flow", "Spec", "--plan", " "), "at least one concrete step")
        self.assertFalse((self.repo / STATE_FILE).exists(), "A refused start left a state.")

    # A state from before the plan was kept still shows the mandatory steps.
    def test_a_missing_plan_and_steps_named_later(self) -> None:
        self.assert_pass("start", "start", "--flow", "Vibe", "--plan", "Make X")
        state = self.state()
        del state["plan"], state["presented"]
        self.set_state(state)
        self.assertIn(f"Current step: {VERIFY} (0 of 4 done)", self.output(self.run_workflow("status")))
        self.assert_pass("plan", "set-plan", "--items", "Make X", "Test X")
        self.assert_pass("step", "set-step", "--status", "Testing", "--text", "Runs the suite")
        self.assertIn("Current step: Make X (0 of 6 done) — Testing: Runs the suite", self.output(self.run_workflow("status")))
        self.assert_fail("long status", ("set-step", "--status", "x" * 33), "1-3 words")
        for _ in range(2):
            self.assert_pass("next", "next-step")
        self.assertIn(f"Current step: {VERIFY} (2 of 6 done)", self.output(self.run_workflow("status")))
        self.assert_fail("nothing of its own left", ("next-step",), "is a mandatory step of the flow")
        self.assert_pass("more", "set-plan", "--items", "Fix X")
        self.assertEqual(self.plan(), [("Make X", "done"), ("Test X", "done"), ("Fix X", "current")])
        self.assert_pass("goes on", "advance")

    def test_build_iterations_are_plan_steps(self) -> None:
        self.assert_pass("start", "start", "--flow", "Spec", "--plan", "Analyse the code", "Propose the design")
        self.set_intake()
        self.assert_pass("intake->design", "advance")
        self.assert_pass("present proposal", "present", "--proposal", self.write_proposal())
        self.assert_pass("approve", "approve", "--gate", "design-approved", "--note", "yes")
        self.assert_pass("design->split", "advance")
        for scope in ("one", "two", "three"):
            self.assert_pass("add", "add-increment", "--scope", scope, "--description", "does it")
        self.assert_pass("move", "move-increment", "--number", "3", "--to", "1")
        self.assert_pass("remove", "remove-increment", "--number", "3")
        self.assert_pass("analysed", "next-step")
        self.assertEqual(self.plan(), [
            ("Analyse the code", "done"), ("Propose the design", "current"), ("three: does it", "next"), ("one: does it", "next"),
        ])
        self.assert_pass("split->branch", "advance")
        self.git("switch", "-q", "-c", "feature/x")
        self.assert_fail("planning is unfinished", ("advance",), "'Propose the design' comes before")
        self.assert_pass("drop it", "set-plan")
        self.assert_pass("branch->docs", "advance")
        self.assert_fail("an iteration ends with its commit", ("next-step",), "is a build iteration")
        self.assert_pass("a step after the iterations", "set-plan", "--items", "Try it on Linux")
        self.complete_increment()
        self.assert_pass("verify->commit", "advance")
        self.git("add", STATE_FILE)
        self.git("commit", "-q", "-m", "feat: x")
        self.assert_pass("commit->build", "advance")
        self.assertEqual(self.plan(), [
            ("Analyse the code", "done"), ("three: does it", "done"), ("one: does it", "current"), ("Try it on Linux", "next"),
        ])

    # A state from before the move resumes from .progress/workflow.json.
    def test_legacy_progress_path(self) -> None:
        self.assert_pass("legacy path start", "start", "--flow", "Supervised", "--plan", "Plan the work")
        (self.repo / ".progress").mkdir()
        (self.repo / ".progress" / "workflow.json").write_text(json.dumps(self.state(), indent=2), encoding="utf-8")
        (self.repo / STATE_FILE).unlink()
        (self.repo / ".progress" / "PROGRESS.md").write_text("old\n", encoding="utf-8")
        self.assert_pass("legacy path resumes", "add-question", "--text", "q")
        self.assertTrue((self.repo / STATE_FILE).is_file(), "The legacy state was not moved into the state file.")
        self.assertFalse((self.repo / ".progress").exists(), "The legacy state was not moved into the state file.")
        self.assertEqual(len(self.state()["questions"]), 1, "The moved state lost its content.")


if __name__ == "__main__":
    unittest.main()
