"""Go through each flow of assets/flow.yaml in a throwaway repository, with the real transparent-agent."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
SCRIPT = Path(
    os.environ.get("TRANSPARENT_AGENT_SCRIPT")
    or SKILL.parents[2] / "external/transparent-agent/plugins/transparent-agent/skills/transparent-agent/scripts/transparent_agent.py"
)
STATE_FILE = ".transparent-agent/progress.an-dr-agents.json"
PROPOSAL = ".tmp-ai-gen/change-proposal/one.html"


class FlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Path(tempfile.mkdtemp(prefix="wf-test-"))
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("commit", "-q", "--allow-empty", "-m", "chore: initial")

    def git(self, *arguments: str) -> str:
        done = subprocess.run(["git", *arguments], cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        return done.stdout.strip()

    def run_script(self, *arguments: str, fails: bool = False) -> str:
        done = subprocess.run(
            [sys.executable, str(SCRIPT), *arguments], cwd=self.repo, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
        )
        output = done.stdout + done.stderr
        self.assertEqual(done.returncode != 0, fails, output)
        return output

    def flow(self, *arguments: str, fails: bool = False) -> str:
        if arguments[:1] == ("go",) and len(arguments) == 1:
            arguments = ("go", "--result", "done")
        return self.run_script("flow", str(SKILL / "assets/flow.yaml"), *arguments, *(["--agent", "Tester"] if arguments else []), fails=fails)

    def refused(self, reason: str, *arguments: str) -> None:
        self.assertIn(reason, self.flow(*arguments, fails=True))

    def go(self, step: str, *exits: str) -> None:
        self.assertIn(f": step {step}\n", self.flow("go", *exits))

    def state(self) -> dict:
        return json.loads((self.repo / STATE_FILE).read_text(encoding="utf-8"))["flow"]

    def begin(self, flow: str) -> str:
        self.run_script("start", "--no-section", "--task", "Make X", "--plan", "Draw X", "--agent", "Tester")
        return self.flow("start", "--flow", flow)

    def commit(self, name: str) -> None:
        (self.repo / name).write_text("x\n", encoding="utf-8")
        self.git("add", name)
        self.git("commit", "-q", "-m", f"feat: {name}")

    def propose(self) -> None:
        path = self.repo / PROPOSAL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<!doctype html>", encoding="utf-8")

    def detail(self) -> None:
        """Gives the plan real parts, as the agent does before it builds."""
        self.run_script("update", "--plan", "Draw X", "Show X", "--agent", "Tester")

    def to_document(self) -> None:
        self.begin("Spec")
        self.go("Design")
        self.propose()
        self.flow("approve", "looks right")
        self.go("Plan")
        self.detail()
        self.go("Branch")
        self.git("switch", "-q", "-c", "feature/x")
        self.go("Document")

    def build(self, name: str) -> None:
        for step in ("Implement", "Verify", "Commit"):
            self.go(step)
        self.commit(name)
        self.go("Next iteration")

    def test_spec_from_request_to_handover(self) -> None:
        self.assertIn("Distil the whole list", self.begin("Spec"))
        self.go("Design")
        self.refused("There is no change-proposal report", "approve", "yes")
        self.propose()
        self.refused("has not approved `Design`", "go")
        self.flow("approve", "looks right")
        self.go("Plan")
        self.refused("every part is known", "go")
        self.detail()
        self.go("Branch")
        self.refused("is the base", "go")
        self.git("switch", "-q", "-c", "feature/x")
        self.go("Document")
        for step in ("Implement", "Verify", "Commit"):
            self.go(step)
        self.refused("Nothing but work files", "go")
        self.git("add", "-f", STATE_FILE)
        self.git("commit", "-q", "-m", "DO-NOT-MERGE: state")
        self.refused("Nothing but work files", "go")
        self.commit("1.txt")
        self.go("Next iteration")
        self.go("Document", "another")
        self.build("2.txt")
        self.go("Approval")
        self.refused("has not approved `Approval`", "go")
        self.flow("approve", "ship it")
        self.go("Handover")
        self.refused("is marked DO-NOT-MERGE:", "go")
        self.git("reset", "-q", "--soft", "main")
        self.git("commit", "-q", "-m", "feat: x")
        self.refused("still carry work files", "go")
        self.git("rm", "-q", "--cached", STATE_FILE)
        self.git("commit", "-q", "--amend", "-m", "feat: x")
        self.assertIn("finished", self.flow("go"))
        self.assertEqual(self.git("config", "--get", "branch.feature/x.an-dr-base"), "main")
        self.assertTrue((self.repo / STATE_FILE).is_file(), "The state must stay for the integration.")

    def test_more_work_goes_on_in_the_same_branch(self) -> None:
        self.to_document()
        self.build("1.txt")
        self.go("Approval")
        for step in ("Plan", "replan"), ("Branch",), ("Document",):
            self.go(*step)
        self.build("2.txt")

    def test_the_work_stays_on_its_branch(self) -> None:
        self.to_document()
        self.git("switch", "-q", "main")
        self.refused("'main' is the base", "go")
        self.git("switch", "-q", "feature/x")
        self.git("config", "branch.feature/x.an-dr-base", "nope")
        self.refused("exists neither locally nor on origin", "go")
        self.git("branch", "dev", "main")
        self.git("config", "branch.feature/x.an-dr-base", "dev")
        self.go("Implement")
        self.assertEqual(self.state()["data"]["base"], "dev")

    def test_supervised_approves_scope_plan_and_every_iteration(self) -> None:
        self.begin("Supervised")
        self.refused("has not approved `Request`", "go")
        self.flow("approve", "that is all")
        self.go("Design")
        self.propose()
        self.flow("approve", "yes")
        self.go("Plan")
        self.refused("has not approved `Plan`", "go")
        self.flow("approve", "go")
        self.detail()
        self.go("Branch")
        self.git("switch", "-q", "-c", "feature/x")
        for step in ("Document", "Implement", "Verify"):
            self.go(step)
        self.flow("approve", "fine")
        self.go("Implement", "failed")
        self.go("Verify")
        self.refused("has not approved `Verify`", "go")

    def test_vibe_asks_only_for_the_result(self) -> None:
        self.git("switch", "-q", "-c", "dev")
        (self.repo / "left.txt").write_text("x", encoding="utf-8")
        self.run_script("start", "--no-section", "--task", "Make X", "--plan", "Draw X", "--agent", "Tester")
        self.refused("uncommitted changes", "start", "--flow", "Vibe")
        (self.repo / "left.txt").unlink()
        self.assertIn("step Branch", self.flow("start", "--flow", "Vibe"))
        self.assertEqual(self.state()["data"]["base"], "dev")
        self.git("switch", "-q", "-c", "feature/x")
        self.refused("every part is known", "go")
        self.detail()
        for step in ("Implement", "Verify", "Commit"):
            self.go(step)
        self.commit("x.txt")
        self.go("Approval")
        self.refused("no exit `replan`", "go", "replan")
        self.go("Implement", "rework")
        for step in ("Verify", "Commit"):
            self.go(step)
        self.commit("y.txt")
        self.go("Approval")
        self.refused("has not approved `Approval`", "go")
        self.flow("approve", "ran it, fine")
        self.go("Handover")
        self.assertIn("finished", self.flow("go"))
        self.run_script("update", "--next", "--agent", "Tester")
        self.run_script("finish", "--agent", "Tester")
        self.assertIn("No problems", self.run_script("check"))
        # A finished flow gives way to the next one.
        self.begin("Spec")
        self.assertEqual(self.state()["step"], "Request")

    def test_the_notebook_is_reminded_after_each_step(self) -> None:
        self.begin("Spec")
        notebook = str(SKILL / "assets/notebook.yaml")
        self.run_script("extension", notebook, "show", "--agent", "Tester")
        said = self.flow("go")
        self.assertIn("Still due for Request; not blocked, write it now:", said)
        self.assertIn("notebook.request:", said)

    def test_an_unfinished_state_of_the_earlier_format_is_not_replaced(self) -> None:
        path = self.repo / STATE_FILE
        path.parent.mkdir()
        path.write_text(json.dumps({"title": "x", "keep": True, "sections": {"workflow": {"flow": "Spec", "phase": "BUILD"}}}), encoding="utf-8")
        self.run_script("start", "--no-section", "--task", "Make X", "--plan", "Draw X", "--agent", "Tester")
        self.refused("earlier format", "start", "--flow", "Spec")


if __name__ == "__main__":
    unittest.main()
