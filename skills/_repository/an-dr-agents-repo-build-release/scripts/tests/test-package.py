"""Check release contents, checksum, and tag validation."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "package.py"


class PackageTests(unittest.TestCase):
    def test_public_content_and_tag(self) -> None:
        with tempfile.TemporaryDirectory(prefix="pkg-test-") as temporary:
            root = Path(temporary)
            for relative in ("AGENTS.md", "README.md", "LICENSE", "skills/README.md", "skills/actions/an-dr-x/SKILL.md", "skills/concepts/an-dr-concept-z/README.md", "skills/_repository/an-dr-agents-repo-y/SKILL.md", "external/other/plugins/tool/skills/outside/SKILL.md", "external/other/README.md"):
                file = root / relative
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(relative, encoding="utf-8")
            (root / "VERSION").write_text("1.2.3", encoding="utf-8")
            (root / "packaging/agent-plugin").mkdir(parents=True)
            (root / "packaging/agent-plugin/plugin.json").write_text(json.dumps({"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", "name": "x", "repository": "https://example.invalid/r"}), encoding="utf-8")
            (root / "skills/actions/an-dr-x/README.md").write_text("[c](../../concepts/an-dr-concept-z/README.md) [r](../../../README.md) [t](../../../tests/README.md#run) [w](https://example.invalid/w)\n", encoding="utf-8")
            (root / "skills/README.md").write_text("[x](actions/an-dr-x/SKILL.md)\n", encoding="utf-8")
            (root / "CHANGELOG.md").write_text("# Changelog\n\n## [Unreleased]\n\nNext.\n\n## [1.2.3] - 2026-01-02\n\nNotes.\n\n## [1.2.2] - 2026-01-01\n\nOld.\n\n[1.2.3]: https://example.invalid\n", encoding="utf-8")
            out = root / "out"

            def invoke(tag: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--out-directory", str(out), "--tag", tag], capture_output=True, text=True, check=False)

            result = invoke("v1.2.3")
            self.assertEqual(result.returncode, 0, result.stderr)
            archive_path = Path(result.stdout.strip())
            self.assertTrue(archive_path.is_file())
            with zipfile.ZipFile(archive_path) as archive:
                names = archive.namelist()
            # Agent Plugins finds skills only at skills/<name>/, so the categories are flattened.
            for required in ("plugin.json", "AGENTS.md", "README.md", "VERSION", "LICENSE", "skills/an-dr-x/SKILL.md", "skills/outside/SKILL.md"):
                self.assertIn(f"agents-1.2.3/{required}", names)
            self.assertFalse(any("_repository" in name or "an-dr-agents-repo-y" in name or "/actions/" in name or "external" in name for name in names))
            with zipfile.ZipFile(archive_path) as archive:
                self.assertEqual(json.loads(archive.read("agents-1.2.3/plugin.json"))["version"], "1.2.3")
                self.assertEqual(archive.read("agents-1.2.3/skills/an-dr-x/README.md").decode(), "[c](../an-dr-concept-z/README.md) [r](../../README.md) [t](https://example.invalid/r/blob/v1.2.3/tests/README.md#run) [w](https://example.invalid/w)\n")
                self.assertEqual(archive.read("agents-1.2.3/skills/README.md").decode(), "[x](an-dr-x/SKILL.md)\n")
            self.assertEqual((out / "release-notes.md").read_text(encoding="utf-8"), "Notes.\n")
            self.assertRegex((out / "SHA256SUMS").read_text(encoding="utf-8"), r"^[0-9a-f]{64}  agents-1\.2\.3\.zip$")
            pre = invoke("v1.2.3-pre.2")
            self.assertEqual(pre.returncode, 0, pre.stderr)
            self.assertEqual(Path(pre.stdout.strip()).name, "agents-1.2.3-pre.2.zip")
            self.assertEqual((out / "release-notes.md").read_text(encoding="utf-8"), "Next.\n")
            for bad in ("v1.2.3-pre.0", "v1.2.3-pre2", "v1.2.3-rc.1"):
                self.assertNotEqual(invoke(bad).returncode, 0, bad)
            (root / ".gitmodules").write_text("", encoding="utf-8")
            (root / "external/other/plugins/tool/skills/outside/SKILL.md").unlink()
            self.assertIn("git submodule update --init", invoke("v1.2.3").stderr)
            wrong = invoke("v9.9.9")
            self.assertNotEqual(wrong.returncode, 0)
            self.assertIn("does not match VERSION", wrong.stderr)


if __name__ == "__main__":
    unittest.main()
