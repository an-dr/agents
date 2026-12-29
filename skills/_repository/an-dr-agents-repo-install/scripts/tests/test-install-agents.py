"""Check the installer end to end in a throwaway home directory."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
INSTALL = SCRIPTS / "install-agents.py"
VERIFY = SCRIPTS / "verify-agents.py"
BEGIN = "<!-- BEGIN agents-install -->"
END = "<!-- END agents-install -->"


class Sandbox:
    """A throwaway home and clone, so no real tool folder is touched."""

    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="agents-install-"))
        self.home = self.root / "home"
        for name in (".claude", ".codex"):
            (self.home / name).mkdir(parents=True)
        self.clone = self.root / "clone"
        for skill in ("actions/demo-one", "conventions/demo-two"):
            (self.clone / "skills" / skill).mkdir(parents=True)
            (self.clone / "skills" / skill / "SKILL.md").write_text("---\nname: demo\n---\n", encoding="utf-8")
        (self.clone / "AGENTS.md").write_text("# policy\n", encoding="utf-8")

    def env(self) -> dict[str, str]:
        return {**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)}

    def run(self, script: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(script), *arguments],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=self.env(),
            check=False,
        )

    def instructions(self, tool: str) -> Path:
        name = "CLAUDE.md" if tool == ".claude" else "AGENTS.md"
        return self.home / tool / name

    def link(self, tool: str, skill: str) -> Path:
        return self.home / tool / "skills" / skill

    def close(self) -> None:
        # Removing a file tree follows a junction, so the links go first.
        for tool in (".claude", ".codex"):
            skills = self.home / tool / "skills"
            if not skills.is_dir():
                continue
            for entry in skills.iterdir():
                if os.path.isjunction(entry):
                    os.rmdir(entry)
                elif entry.is_symlink():
                    os.unlink(entry)
        shutil.rmtree(self.root, ignore_errors=True)


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sandbox = Sandbox()
        self.addCleanup(self.sandbox.close)

    def install(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return self.sandbox.run(INSTALL, "--agents-root", str(self.sandbox.clone), *arguments)

    def test_install_writes_blocks_and_links_then_stays_current(self) -> None:
        first = self.install()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn(f"Agents root: {self.sandbox.clone}", first.stdout)
        self.assertIn("Tools: Claude Code, Codex", first.stdout)
        for tool in (".claude", ".codex"):
            with self.subTest(tool=tool):
                content = self.sandbox.instructions(tool).read_text(encoding="utf-8")
                self.assertTrue(content.startswith(BEGIN))
                self.assertTrue(content.endswith(END + "\n"))
                self.assertIn(self.sandbox.clone.as_posix() + "/AGENTS.md", content)
                for skill in ("demo-one", "demo-two"):
                    self.assertTrue((self.sandbox.link(tool, skill) / "SKILL.md").is_file())
                self.assertIn("created=2", first.stdout)

        second = self.install()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("instructions  current", second.stdout)
        self.assertIn("skills        current=2", second.stdout)

    def test_a_clone_reached_by_another_name_is_the_same_clone(self) -> None:
        alias = self.sandbox.root / "alias"
        if os.name == "nt":
            subprocess.run(["cmd.exe", "/c", "mklink", "/J", str(alias), str(self.sandbox.clone)], capture_output=True, check=True)
            self.addCleanup(os.rmdir, alias)
        else:
            alias.symlink_to(self.sandbox.clone, target_is_directory=True)

        def install() -> str:
            result = self.sandbox.run(INSTALL, "--agents-root", str(alias), "--tools", "codex")
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        install()
        self.assertIn("skills        current=2", install())
        shutil.rmtree(self.sandbox.clone / "skills" / "actions" / "demo-one")
        self.assertIn("pruned        demo-one", install())

    def test_a_skill_from_another_repository_is_fetched_and_linked(self) -> None:
        def git(folder: Path, *arguments: str) -> None:
            identity = ("-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c", "protocol.file.allow=always")
            subprocess.run(["git", "-C", str(folder), *identity, *arguments], check=True, capture_output=True)

        other = self.sandbox.root / "other"
        skill = other / "plugins/tool/skills/outside"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: outside\n---\n", encoding="utf-8")
        for folder in (other, self.sandbox.clone):
            git(folder, "init", "-q")
        git(other, "add", "-A")
        git(other, "commit", "-qm", "i")
        git(self.sandbox.clone, "submodule", "add", "-q", str(other), "external/other")
        git(self.sandbox.clone, "commit", "-qm", "i")
        git(self.sandbox.clone, "submodule", "deinit", "-f", "external/other")
        # A fresh clone has no local copy to restore the submodule from.
        os.replace(self.sandbox.clone / ".git/modules", self.sandbox.root / "modules-aside")

        # Git refuses a submodule from a local folder unless the environment allows it.
        allow = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "protocol.file.allow", "GIT_CONFIG_VALUE_0": "always"}
        with unittest.mock.patch.dict(os.environ, {"GIT_ALLOW_PROTOCOL": "none"}):
            refused = self.install()
        self.assertEqual(refused.returncode, 1)
        self.assertIn("submodule update --init", refused.stderr)
        with unittest.mock.patch.dict(os.environ, allow):
            result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Fetching external/other", result.stdout)
        self.assertTrue((self.sandbox.link(".claude", "outside") / "SKILL.md").is_file())
        self.assertEqual(self.sandbox.run(VERIFY, "--agents-root", str(self.sandbox.clone)).returncode, 0)

        (skill / "SKILL.md").unlink()
        (self.sandbox.clone / "external/other/plugins/tool/skills/outside/SKILL.md").unlink()
        self.assertIn("outside", self.install().stdout)
        self.assertFalse(os.path.lexists(self.sandbox.link(".claude", "outside")))

    def test_existing_content_survives_and_the_block_is_replaced(self) -> None:
        instructions = self.sandbox.instructions(".claude")
        instructions.write_text("user text\n\n" + BEGIN + "\nold\n" + END + "\n", encoding="utf-8")
        result = self.install("--tools", "claude")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("instructions  updated", result.stdout)
        content = instructions.read_text(encoding="utf-8")
        self.assertTrue(content.startswith("user text\n\n"))
        self.assertIn("## Global agent workflow", content)
        self.assertNotIn("old", content)

    def test_skip_skills_writes_blocks_only(self) -> None:
        result = self.install("--skip-skills")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skills        skipped", result.stdout)
        self.assertTrue(self.sandbox.instructions(".codex").is_file())
        self.assertFalse((self.sandbox.home / ".codex" / "skills").exists())

    def test_conflict_exits_two_and_force_replaces_the_directory(self) -> None:
        real = self.sandbox.link(".claude", "demo-one")
        real.mkdir(parents=True)
        (real / "keep.txt").write_text("real\n", encoding="utf-8")

        conflict = self.install("--tools", "claude")
        self.assertEqual(conflict.returncode, 2, conflict.stderr)
        self.assertIn("## Conflicts", conflict.stdout)
        self.assertIn("exists as a real directory (conflict)", conflict.stdout)
        self.assertIn("re-run with --force", conflict.stdout)
        self.assertTrue((real / "keep.txt").is_file())

        forced = self.install("--tools", "claude", "--force")
        self.assertEqual(forced.returncode, 0, forced.stderr)
        self.assertTrue((self.sandbox.link(".claude", "demo-one") / "SKILL.md").is_file())
        self.assertFalse((real / "keep.txt").exists())

    def test_uninstall_removes_links_and_blocks(self) -> None:
        self.assertEqual(self.install().returncode, 0)
        result = self.install("--uninstall")
        self.assertEqual(result.returncode, 0, result.stderr)
        for tool in (".claude", ".codex"):
            with self.subTest(tool=tool):
                self.assertIn("instructions  removed", result.stdout)
                self.assertFalse(self.sandbox.instructions(tool).exists())
                self.assertFalse(os.path.lexists(self.sandbox.link(tool, "demo-one")))

    def test_stale_clone_link_is_pruned(self) -> None:
        stale = self.sandbox.link(".codex", "demo-gone")
        stale.parent.mkdir(parents=True, exist_ok=True)
        (self.sandbox.clone / "skills" / "actions" / "demo-gone").mkdir(parents=True)
        (self.sandbox.clone / "skills" / "actions" / "demo-gone" / "SKILL.md").write_text("gone\n", encoding="utf-8")
        self.assertEqual(self.install("--tools", "codex").returncode, 0)
        (self.sandbox.clone / "skills" / "actions" / "demo-gone").rename(self.sandbox.root / "moved-away")

        result = self.install("--tools", "codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("pruned        demo-gone", result.stdout)
        self.assertFalse(os.path.lexists(stale))

    def test_unknown_tool_and_missing_root_are_reported(self) -> None:
        unknown = self.install("--tools", "unknown-tool")
        self.assertEqual(unknown.returncode, 1)
        self.assertIn("Unknown tool id(s): unknown-tool", unknown.stderr)
        self.assertIn("Known ids: antigravity, claude, codex, copilot, deepseek, gemini, opencode", unknown.stderr)

        missing = self.sandbox.run(INSTALL, "--agents-root", str(self.sandbox.root / "absent"))
        self.assertEqual(missing.returncode, 1)
        self.assertIn("does not exist", missing.stderr)

    def test_no_detected_tool_is_reported(self) -> None:
        empty = self.sandbox.root / "empty-home"
        empty.mkdir()
        env = {**os.environ, "HOME": str(empty), "USERPROFILE": str(empty)}
        result = subprocess.run(
            [sys.executable, str(INSTALL), "--agents-root", str(self.sandbox.clone)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("No supported tool found", result.stderr)

    def test_antigravity_detected_via_app_or_cli_dir_without_matching_gemini_only(self) -> None:
        gemini_only = self.sandbox.root / "gemini-only"
        (gemini_only / ".gemini").mkdir(parents=True)
        env = {**os.environ, "HOME": str(gemini_only), "USERPROFILE": str(gemini_only)}
        only_gemini = subprocess.run(
            [sys.executable, str(INSTALL), "--agents-root", str(self.sandbox.clone)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
        )
        self.assertEqual(only_gemini.returncode, 0, only_gemini.stderr)
        self.assertIn("Tools: Gemini CLI", only_gemini.stdout)
        self.assertFalse((gemini_only / ".gemini" / "config").exists())

        for marker in (".gemini/antigravity", ".gemini/antigravity-cli"):
            with self.subTest(marker=marker):
                agy_home = self.sandbox.root / marker.replace("/", "-")
                (agy_home / marker).mkdir(parents=True)
                agy_env = {**os.environ, "HOME": str(agy_home), "USERPROFILE": str(agy_home)}
                installed = subprocess.run(
                    [sys.executable, str(INSTALL), "--agents-root", str(self.sandbox.clone)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", env=agy_env, check=False,
                )
                self.assertEqual(installed.returncode, 0, installed.stderr)
                self.assertIn("Tools: Antigravity, Gemini CLI", installed.stdout)
                self.assertTrue((agy_home / ".gemini" / "config" / "AGENTS.md").is_file())
                config_path = agy_home / ".gemini" / "config" / "skills.json"
                self.assertTrue(config_path.is_file())
                config = json.loads(config_path.read_text(encoding="utf-8"))
                paths = [entry["path"] for entry in config["entries"]]
                self.assertEqual(
                    paths,
                    [
                        (self.sandbox.clone / "skills" / "actions").as_posix(),
                        (self.sandbox.clone / "skills" / "conventions").as_posix(),
                    ],
                )

    def test_antigravity_skills_json_preserves_user_entries_and_uninstalls_cleanly(self) -> None:
        agy_home = self.sandbox.root / "agy-preserve"
        config_dir = agy_home / ".gemini" / "config"
        config_dir.mkdir(parents=True)
        config_path = config_dir / "skills.json"
        config_path.write_text(
            json.dumps({"entries": [{"path": "~/personal-skills"}]}, indent=2) + "\n",
            encoding="utf-8",
        )
        env = {**os.environ, "HOME": str(agy_home), "USERPROFILE": str(agy_home)}
        run = lambda *args: subprocess.run(
            [sys.executable, str(INSTALL), "--agents-root", str(self.sandbox.clone), "--tools", "antigravity", *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
        )
        first = run()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("skills        updated", first.stdout)
        entries = json.loads(config_path.read_text(encoding="utf-8"))["entries"]
        self.assertEqual(entries[0], {"path": "~/personal-skills"})
        self.assertEqual(len(entries), 3)

        second = run()
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn("skills        current", second.stdout)

        removed = run("--uninstall")
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertEqual(json.loads(config_path.read_text(encoding="utf-8")), {"entries": [{"path": "~/personal-skills"}]})

    def test_antigravity_skills_json_replaces_old_clone_roots_on_move(self) -> None:
        agy_home = self.sandbox.root / "agy-move"
        (agy_home / ".gemini" / "config").mkdir(parents=True)
        env = {**os.environ, "HOME": str(agy_home), "USERPROFILE": str(agy_home)}
        moved_clone = self.sandbox.root / "clone-moved"
        shutil.copytree(self.sandbox.clone, moved_clone)

        first = subprocess.run(
            [sys.executable, str(INSTALL), "--agents-root", str(self.sandbox.clone), "--tools", "antigravity"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
        )
        self.assertEqual(first.returncode, 0, first.stderr)

        second = subprocess.run(
            [sys.executable, str(INSTALL), "--agents-root", str(moved_clone), "--tools", "antigravity"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, check=False,
        )
        self.assertEqual(second.returncode, 0, second.stderr)
        paths = [entry["path"] for entry in json.loads((agy_home / ".gemini" / "config" / "skills.json").read_text(encoding="utf-8"))["entries"]]
        self.assertEqual(
            paths,
            [
                (moved_clone / "skills" / "actions").as_posix(),
                (moved_clone / "skills" / "conventions").as_posix(),
            ],
        )


if __name__ == "__main__":
    unittest.main()
