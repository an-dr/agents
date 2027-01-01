"""Break a disposable copy of the repository one way at a time and expect a named break."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[5]
CHECKER = Path(__file__).resolve().parents[1] / "check-registration.py"


def copied_without(folder: str, names: list[str]) -> set[str]:
    """Leaves out what the check does not read; of the assets it reads flow files."""
    left_out = shutil.ignore_patterns("scripts", "fixtures", "*.zip")(folder, names)
    return left_out | {name for name in names if Path(folder).name == "assets" and not name.endswith(".yaml")}


CYCLE = "an-dr-dev-debug -> an-dr-dev-implement-adversarial-ut -> an-dr-dev-debug"


class RegistrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="check-registration-")
        self.root = Path(self.temporary.name)
        self.new_fixture()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def new_fixture(self) -> None:
        shutil.rmtree(self.root / "skills", ignore_errors=True)
        shutil.copytree(REPOSITORY / "skills", self.root / "skills", ignore=copied_without)
        outside = self.root / "external/transparent-agent/plugins/transparent-agent/skills/transparent-agent"
        outside.mkdir(parents=True, exist_ok=True)
        (outside / "SKILL.md").write_text("---\nname: transparent-agent\n---\n", encoding="utf-8")

    def edit(self, path: str, old: str, new: str) -> None:
        file = self.root / path
        text = file.read_text(encoding="utf-8")
        self.assertIn(old, text, f"Fixture text '{old}' not found in {path}.")
        file.write_text(text.replace(old, new), encoding="utf-8")

    def append(self, path: str, text: str) -> None:
        with (self.root / path).open("a", encoding="utf-8") as stream:
            stream.write(f"\n{text}\n")

    def run_checker(self, *arguments: str) -> tuple[int, str]:
        result = subprocess.run(
            [sys.executable, str(CHECKER), "--root", str(self.root), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return result.returncode, result.stdout + result.stderr

    def assert_check(self, case: str, expected_exit: int, expected_text: str, *arguments: str) -> None:
        code, output = self.run_checker(*arguments)
        self.assertEqual(code, expected_exit, f"{case}: exit {code}, expected {expected_exit}.\n{output}")
        if expected_text:
            self.assertIn(expected_text, output, f"{case}: output lacks '{expected_text}'.\n{output}")

    def test_clean_copy(self) -> None:
        self.assert_check("clean copy", 0, "Registration check passed")

    def test_a_skill_of_another_repository(self) -> None:
        self.append("skills/actions/an-dr-dev-debug/SKILL.md", "Use `transparent-agent`.")
        self.assert_check("undeclared", 1, "names transparent-agent but does not declare it")
        self.new_fixture()
        shutil.rmtree(self.root / "external")
        self.assert_check("not checked out", 1, "git submodule update --init")

    def test_a_skill_named_in_a_flow_file(self) -> None:
        flow = self.root / "skills/actions/an-dr-dev-debug/assets/flow.yaml"
        flow.parent.mkdir(exist_ok=True)
        flow.write_text('instruction = "Use `an-dr-dev-integrate`."\n', encoding="utf-8")
        self.assert_check("flow file", 1, "names an-dr-dev-integrate but does not declare it")

    def test_unregistered_folder(self) -> None:
        folder = self.root / "skills/actions/an-dr-dev-unregistered"
        folder.mkdir()
        (folder / "SKILL.md").write_text("---\nname: an-dr-dev-unregistered\n---\n", encoding="utf-8")
        self.assert_check("unregistered folder", 1, "missing from the skills/README.md table")

    def test_unknown_category(self) -> None:
        (self.root / "skills/loose").mkdir()
        self.assert_check("unknown category", 1, "is not a category folder")

    def test_folder_and_type_disagree(self) -> None:
        (self.root / "skills/actions/an-dr-dev-debug").rename(self.root / "skills/concepts/an-dr-dev-debug")
        self.assert_check("folder and type disagree", 1, "is a action but sits in concepts")

    def test_invalid_type(self) -> None:
        self.edit("skills/actions/an-dr-dev-debug/SKILL.md", "an-dr.type: action", "an-dr.type: tool")
        self.assert_check("invalid type", 1, "an-dr.type is 'tool'")

    def test_concept_name_lacks_its_type(self) -> None:
        (self.root / "skills/concepts/an-dr-concept-ai-slop").rename(self.root / "skills/concepts/an-dr-ai-slop")
        self.assert_check("concept name lacks its type", 1, "is a concept, so its name needs 'concept-'")

    def test_concept_with_a_script(self) -> None:
        (self.root / "skills/concepts/an-dr-concept-ai-slop/helper.py").write_text("# helper", encoding="utf-8")
        self.assert_check("concept with a script", 1, "a concept allows only SKILL.md, README.md, and evals/")

    def test_concept_declares_dependencies(self) -> None:
        self.edit("skills/concepts/an-dr-concept-ai-slop/SKILL.md", "an-dr.dependencies: PROHIBITED", "an-dr.dependencies: none")
        self.assert_check("concept declares dependencies", 1, "its an-dr.dependencies must be PROHIBITED")

    def test_convention_declares_dependencies(self) -> None:
        self.edit("skills/conventions/an-dr-convention-markdown/SKILL.md", "an-dr.dependencies: PROHIBITED", "an-dr.dependencies: none")
        self.assert_check("convention declares dependencies", 1, "its an-dr.dependencies must be PROHIBITED")

    def test_convention_names_another_skill(self) -> None:
        self.append("skills/conventions/an-dr-convention-markdown/SKILL.md", "See `an-dr-concept-ai-slop` for more.")
        self.assert_check("convention names another skill", 1, "is PROHIBITED from depending on other skills but names an-dr-concept-ai-slop")

    def test_general_skill_depends_on_a_repository_skill(self) -> None:
        self.edit("skills/actions/an-dr-dev-test/SKILL.md", "an-dr.dependencies: ", "an-dr.dependencies: an-dr-agents-repo-install ")
        self.append("skills/actions/an-dr-dev-test/SKILL.md", "See `an-dr-agents-repo-install`.")
        self.assert_check("general skill depends on a repository skill", 1, "a skill of the repository itself")

    def test_undeclared_skill(self) -> None:
        self.edit("skills/actions/an-dr-dev-integrate/SKILL.md", "pull-request an-dr-git-modify-history", "pull-request")
        self.assert_check("undeclared skill", 1, "names an-dr-git-modify-history but does not declare it in dependencies")

    def test_unused_declaration(self) -> None:
        self.edit("skills/actions/an-dr-dev-implement-adversarial-ut/SKILL.md", "an-dr.dependencies: none", "an-dr.dependencies: an-dr-dev-debug")
        self.assert_check("unused declaration", 1, "declares an-dr-dev-debug but never names it")

    def test_prohibited_skill_names_another(self) -> None:
        self.append("skills/concepts/an-dr-concept-evidence-grounding/SKILL.md", "See `an-dr-dev-implement-code` for more.")
        self.assert_check("prohibited skill names another", 1, "is PROHIBITED from depending on other skills but names an-dr-dev-implement-code")

    def test_cycle_is_reported_and_can_fail(self) -> None:
        self.edit("skills/actions/an-dr-dev-implement-adversarial-ut/SKILL.md", "an-dr.dependencies: none", "an-dr.dependencies: an-dr-dev-debug")
        self.append("skills/actions/an-dr-dev-implement-adversarial-ut/SKILL.md", "Pair it with `an-dr-dev-debug`.")
        self.edit("skills/actions/an-dr-dev-debug/SKILL.md", "an-dr.dependencies: none", "an-dr.dependencies: an-dr-dev-implement-adversarial-ut")
        self.append("skills/actions/an-dr-dev-debug/SKILL.md", "Pair it with `an-dr-dev-implement-adversarial-ut`.")
        self.assert_check("cycle is reported", 0, CYCLE)
        self.assert_check("cycle fails on request", 1, CYCLE, "--fail-on-cycle")

    def test_layout_path(self) -> None:
        self.edit("skills/actions/an-dr-files-make-screengif/SKILL.md", "<skill>/", "agents/skills/an-dr-files-make-screengif/")
        self.assert_check("layout path", 1, "repository-layout path")

    def test_root_code(self) -> None:
        (self.root / "lib").mkdir()
        (self.root / "lib/Shared.py").write_text("# shared", encoding="utf-8")
        self.assert_check("root code", 1, "code outside skills/")

    def test_progress_folder_is_ignored(self) -> None:
        (self.root / ".transparent-agent").mkdir()
        (self.root / ".transparent-agent/open-progress.py").write_text("# viewer", encoding="utf-8")
        self.assert_check("progress folder", 0, "Registration check passed")

    def test_required_tests(self) -> None:
        self.assert_check("all skills have test suites, including concepts", 0, "Registration check passed", "--require-tests")

    def test_missing_test_suite(self) -> None:
        (self.root / "skills/actions/an-dr-dev-debug/evals").rename(self.root / "skills/actions/an-dr-dev-debug/tests-disabled")
        self.assert_check("missing tests folder", 1, "missing evals/evals.json", "--require-tests")

    def test_missing_concept_cases(self) -> None:
        (self.root / "skills/concepts/an-dr-concept-ai-slop/evals/evals.json").rename(
            self.root / "skills/concepts/an-dr-concept-ai-slop/evals/cases-disabled.json"
        )
        self.assert_check("missing concept cases", 1, "missing evals/evals.json", "--require-tests")

    def test_missing_evaluation_intent(self) -> None:
        (self.root / "skills/concepts/an-dr-concept-ai-slop/evals/EVAL.md").rename(
            self.root / "skills/concepts/an-dr-concept-ai-slop/evals/intent-disabled.md"
        )
        self.assert_check("missing evaluation intent", 1, "missing evals/EVAL.md", "--require-tests")


if __name__ == "__main__":
    unittest.main()
