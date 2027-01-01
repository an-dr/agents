"""Verify section ownership, reader restrictions, and removal."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "wip.py"
FILE = ".transparent-agent/progress.an-dr-agents.json"
OWNER = ("--section", "workflow", "--owner", "an-dr-dev-follow-workflow")


class WipTests(unittest.TestCase):
    def test_registered_access(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wip-test-") as temporary:
            root = Path(temporary)
            state = root / "state.json"
            state.write_text(json.dumps({"flow": "Vibe", "phase": "BUILD", "baseBranch": "dev"}), encoding="utf-8")
            owner = ("--section", "workflow", "--owner", "an-dr-dev-follow-workflow")

            def run(*arguments: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run([sys.executable, str(SCRIPT), *arguments, "--root", str(root)], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)

            self.assertEqual(run("get", "--section", "workflow", "--reader", "an-dr-dev-follow-workflow").stdout.strip(), "null")
            self.assertEqual(run("set", *owner, "--json-path", str(state)).returncode, 0)
            self.assertTrue((root / FILE).is_file())
            self.assertEqual(run("get", "--section", "workflow", "--field", "phase", "--reader", "an-dr-agents-repo-verify-installation").stdout.strip(), '"BUILD"')
            self.assertEqual(run("get", "--section", "workflow", "--field", "phase", "--reader", "an-dr-dev-integrate").stdout.strip(), '"BUILD"')
            self.assertEqual(run("get", "--section", "workflow", "--field", "finishedAt", "--reader", "an-dr-dev-integrate").stdout.strip(), "null")
            whole = json.loads(run("get", "--section", "workflow", "--reader", "an-dr-dev-follow-workflow").stdout)
            self.assertEqual(whole["phase"], "BUILD")

            for label, text, arguments in (
                ("unknown section", "Unknown section", ("get", "--section", "nope", "--reader", "x")),
                ("foreign writer", "belongs to", ("set", "--section", "workflow", "--owner", "an-dr-dev-integrate", "--json-path", str(state))),
                ("unlisted reader", "may not read section", ("get", "--section", "workflow", "--field", "phase", "--reader", "an-dr-dev-review")),
                ("unlisted field", "may not read 'workflow.baseBranch'", ("get", "--section", "workflow", "--field", "baseBranch", "--reader", "an-dr-agents-repo-verify-installation")),
                ("whole-section read", "named fields", ("get", "--section", "workflow", "--reader", "an-dr-agents-repo-verify-installation")),
            ):
                with self.subTest(label=label):
                    result = run(*arguments)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(text, result.stderr)
            state.write_text('{"flow":"Vibe","invented":1}', encoding="utf-8")
            unknown = run("set", *owner, "--json-path", str(state))
            self.assertNotEqual(unknown.returncode, 0)
            self.assertIn("has no field", unknown.stderr)
            self.assertEqual(run("remove", *owner).returncode, 0)
            self.assertFalse((root / ".transparent-agent").exists())

    def test_the_file_is_an_extension_of_the_standard(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wip-test-") as temporary:
            root = Path(temporary)
            state = root / "state.json"
            state.write_text('{"flow": "Vibe"}', encoding="utf-8")
            command = [sys.executable, str(SCRIPT), "set", *OWNER, "--json-path", str(state), "--root", str(root)]
            subprocess.run(command, check=True)
            data = json.loads((root / FILE).read_text(encoding="utf-8"))
            (root / FILE).write_text(json.dumps({**data, "items": ["one"]}), encoding="utf-8")
            subprocess.run(command, check=True)
            data = json.loads((root / FILE).read_text(encoding="utf-8"))
            self.assertEqual((data["title"], data["keep"]), ("an-dr agents", True))
            self.assertEqual(data["items"], ["one"], "A write dropped what the standard's script wrote.")

    def test_the_state_of_a_flow_is_read_as_the_workflow_and_never_written(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wip-test-") as temporary:
            root = Path(temporary)
            (root / FILE).parent.mkdir()
            flow = {"title": "x", "keep": True, "flow": {"name": "Spec", "step": "Design", "data": {"base": "dev"}}}
            (root / FILE).write_text(json.dumps(flow), encoding="utf-8")

            def run(*arguments: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run([sys.executable, str(SCRIPT), *arguments, "--root", str(root)], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)

            for field, value in (("phase", '"Design"'), ("baseBranch", '"dev"'), ("finishedAt", "null")):
                self.assertEqual(run("get", "--section", "workflow", "--field", field, "--reader", "an-dr-dev-integrate").stdout.strip(), value)
            self.assertIn("only transparent-agent", run("remove", *OWNER).stderr)
            self.assertEqual(json.loads((root / FILE).read_text(encoding="utf-8")), flow)

    def test_a_state_in_its_old_place_is_read_and_moved_by_the_next_write(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wip-test-") as temporary:
            root = Path(temporary).resolve()  # the script prints the full path, never a shortened one
            old = root / "tmp-agent-wip.json"
            old.write_text('{"schemaVersion": 1, "sections": {"workflow": {"flow": "Spec"}}}', encoding="utf-8")

            def run(*arguments: str) -> str:
                command = [sys.executable, str(SCRIPT), *arguments, "--root", str(root)]
                return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()

            self.assertEqual(Path(run("path")), old)
            self.assertEqual(run("get", "--section", "workflow", "--reader", OWNER[-1]), '{"flow":"Spec"}')
            self.assertTrue(old.is_file(), "Reading moved the state.")
            state = root / "state.json"
            state.write_text('{"flow": "Vibe"}', encoding="utf-8")
            run("set", *OWNER, "--json-path", str(state))
            self.assertFalse(old.exists())
            self.assertEqual(run("get", "--section", "workflow", "--reader", OWNER[-1]), '{"flow":"Vibe"}')
            self.assertEqual(Path(run("path")), root / FILE)


if __name__ == "__main__":
    unittest.main()
