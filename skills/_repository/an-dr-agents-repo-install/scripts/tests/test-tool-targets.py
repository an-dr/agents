"""Check the tool targets and the managed block."""

from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
INSTALL = SCRIPTS / "install-agents.py"
sys.path.insert(0, str(SCRIPTS))  # as when Python runs the script itself
ALL_IDS = ("antigravity", "claude", "codex", "copilot", "deepseek", "gemini", "opencode")


class ToolTargetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.module = runpy.run_path(str(INSTALL))

    def test_seven_unique_targets_under_their_home(self) -> None:
        targets = self.module["tool_targets"](list(ALL_IDS))
        self.assertEqual(len(targets), 7)
        self.assertEqual(len({target.id for target in targets}), 7)
        for target in targets:
            with self.subTest(tool=target.id):
                self.assertTrue(target.id and target.name)
                self.assertTrue(target.instructions.is_relative_to(target.home))
                if target.skills_dir is not None:
                    self.assertTrue(target.skills_dir.is_relative_to(target.home))

    def test_antigravity_target_and_its_block(self) -> None:
        tool = self.module["tool_targets"](["antigravity"])[0]
        home = Path.home()
        self.assertEqual(tool.name, "Antigravity")
        self.assertEqual(tool.home, home / ".gemini" / "config")
        self.assertEqual(tool.instructions, home / ".gemini" / "config" / "AGENTS.md")
        self.assertEqual(tool.skills_dir, home / ".gemini" / "config" / "skills")
        self.assertEqual(tool.skills_config, home / ".gemini" / "config" / "skills.json")
        self.assertFalse(tool.supports_import)
        self.assertEqual(
            tool.detect_paths,
            (home / ".gemini" / "config", home / ".gemini" / "antigravity", home / ".gemini" / "antigravity-cli"),
        )
        root = self.module["resolve_agents_root"](None)
        policy = root.as_posix() + "/AGENTS.md"
        block = self.module["build_block"](root, tool.supports_import)
        self.assertIn(policy, block)
        self.assertNotIn("@" + policy, block)

    def test_deepseek_target_and_its_block(self) -> None:
        targets = [target for target in self.module["tool_targets"](list(ALL_IDS)) if target.id == "deepseek"]
        self.assertEqual(len(targets), 1)
        tool = targets[0]
        home = Path.home()
        self.assertEqual(tool.name, "DeepSeek Harness")
        self.assertEqual(tool.home, home / ".dsh")
        self.assertEqual(tool.instructions, home / ".dsh" / "AGENTS.md")
        self.assertEqual(tool.skills_dir, home / ".dsh" / "skills")
        # DeepSeek Harness does not expand @ imports in its instruction files.
        self.assertFalse(tool.supports_import)

        root = self.module["resolve_agents_root"](None)
        policy = root.as_posix() + "/AGENTS.md"
        block = self.module["build_block"](root, tool.supports_import)
        self.assertIn(policy, block)
        self.assertNotIn("@" + policy, block)

    def test_import_capable_tool_gets_an_at_reference(self) -> None:
        tool = self.module["tool_targets"](["claude"])[0]
        self.assertTrue(tool.supports_import)
        root = self.module["resolve_agents_root"](None)
        policy = root.as_posix() + "/AGENTS.md"
        self.assertIn("@" + policy, self.module["build_block"](root, tool.supports_import))

    def test_unknown_tool_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.module["tool_targets"](["unknown-tool"])


if __name__ == "__main__":
    unittest.main()
