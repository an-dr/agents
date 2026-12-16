"""Verify a global agents install: clone health, managed instruction blocks, and skill links."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


# --- shared helpers begin ---
# Copied verbatim into install-agents.py and verify-agents.py; owner: this skill.
# Each script stays standalone, so neither imports the other.

SELF = Path(__file__).resolve()

BEGIN_MARKER = "<!-- BEGIN agents-install -->"
END_MARKER = "<!-- END agents-install -->"
BLOCK_PATTERN = re.compile(re.escape(BEGIN_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL)


@dataclass(frozen=True)
class ToolTarget:
    """One tool's user-level instruction file and skills directory."""

    id: str
    name: str
    home: Path
    instructions: Path
    skills_dir: Path | None
    supports_import: bool
    detect_paths: tuple[Path, ...] = ()

    def is_present(self) -> bool:
        """Whether this tool has an existing configuration or data directory."""
        paths = self.detect_paths or (self.home,)
        return any(path.exists() for path in paths)


def default_agents_root() -> Path:
    """The clone holding this script: <root>/skills/<category>/<skill>/scripts/."""
    return SELF.parent.parent.parent.parent.parent


def resolve_agents_root(requested: str | None) -> Path:
    """Resolve the agents clone root, defaulting to the clone that holds this script."""
    candidate = Path(requested).expanduser() if requested else default_agents_root()
    if not candidate.exists():
        raise FileNotFoundError(f"Agents root '{candidate}' does not exist.")
    root = Path(os.path.abspath(candidate))
    for required in ("AGENTS.md", "skills"):
        if not (root / required).exists():
            raise FileNotFoundError(f"Agents root '{root}' has no '{required}'; point --agents-root at a clone of the agents repository.")
    return root


def tool_targets(only: Sequence[str] | None = None) -> list[ToolTarget]:
    """Describe the supported tools: those in `only`, else those whose home directory exists."""
    home = Path.home()
    all_targets = [
        ToolTarget(
            "antigravity",
            "Antigravity",
            home / ".gemini" / "config",
            home / ".gemini" / "config" / "AGENTS.md",
            home / ".gemini" / "config" / "skills",
            False,
            detect_paths=(
                home / ".gemini" / "config",
                home / ".gemini" / "antigravity",
                home / ".gemini" / "antigravity-cli",
            ),
        ),
        ToolTarget("claude", "Claude Code", home / ".claude", home / ".claude" / "CLAUDE.md", home / ".claude" / "skills", True),
        ToolTarget("codex", "Codex", home / ".codex", home / ".codex" / "AGENTS.md", home / ".codex" / "skills", False),
        ToolTarget("copilot", "GitHub Copilot CLI", home / ".copilot", home / ".copilot" / "copilot-instructions.md", home / ".copilot" / "skills", False),
        ToolTarget("deepseek", "DeepSeek Harness", home / ".dsh", home / ".dsh" / "AGENTS.md", home / ".dsh" / "skills", False),
        ToolTarget("gemini", "Gemini CLI", home / ".gemini", home / ".gemini" / "GEMINI.md", None, False),
        ToolTarget("opencode", "opencode", home / ".config" / "opencode", home / ".config" / "opencode" / "AGENTS.md", None, False),
    ]
    if only:
        known = {target.id for target in all_targets}
        unknown = [name for name in only if name not in known]
        if unknown:
            raise ValueError(f"Unknown tool id(s): {', '.join(unknown)}. Known ids: {', '.join(target.id for target in all_targets)}.")
        return [target for target in all_targets if target.id in only]
    return [target for target in all_targets if target.is_present()]


def skill_directories(agents_root: Path) -> list[Path]:
    """Every skill of the clone, one level below a category folder, and those its submodules bring."""
    folders = [*(agents_root / "skills").glob("*/*"), *(agents_root / "external").glob("*/plugins/*/skills/*")]
    return sorted((path for path in folders if (path / "SKILL.md").is_file()), key=lambda path: path.name)


def build_block(agents_root: Path, supports_import: bool) -> str:
    """Build the managed instruction block for one tool."""
    policy = agents_root.as_posix() + "/AGENTS.md"
    if supports_import:
        reference = f"Base engineering policy: @{policy}"
    else:
        reference = f"Base engineering policy lives at `{policy}`. Read that file before\nstarting any task that changes files in an opted-in repository."
    return "\n".join(
        [
            BEGIN_MARKER,
            "## Global agent workflow",
            "",
            reference,
            "",
            "Engage that policy only when the current repository opts in \u2014 any of:",
            "",
            "- a root `AGENTS.md` or `CLAUDE.md` that references it;",
            "- an existing `.transparent-agent/progress.an-dr-agents.json`;",
            "- the user naming a flow (Vibe, Spec, Supervised) or one of its skills.",
            "",
            "Otherwise its skills stay available on request, but do not propose a flow,",
            "create a branch, or write `.transparent-agent/progress.an-dr-agents.json`.",
            END_MARKER,
        ]
    )


def read_text(path: Path) -> str:
    """Read a file as UTF-8 without dropping its BOM or its line endings."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return handle.read()


def write_text(path: Path, text: str) -> None:
    """Write UTF-8 without a BOM, keeping the line endings already in the text."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def set_managed_block(path: Path, block: str) -> str:
    """Write the managed block, replacing an existing block and leaving surrounding content alone."""
    if not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        write_text(path, block + "\n")
        return "created"
    existing = read_text(path)
    match = BLOCK_PATTERN.search(existing)
    if match:
        if match.group(0) == block:
            return "current"
        write_text(path, BLOCK_PATTERN.sub(lambda _: block, existing, count=1))
        return "updated"
    write_text(path, existing.rstrip() + "\n\n" + block + "\n")
    return "created"


def remove_managed_block(path: Path) -> str:
    """Remove the managed block, keeping any other content."""
    if not path.exists():
        return "absent"
    existing = read_text(path)
    if not existing or not BLOCK_PATTERN.search(existing):
        return "absent"
    remainder = BLOCK_PATTERN.sub("", existing, count=1).strip()
    if remainder:
        write_text(path, remainder + "\n")
    else:
        path.unlink()
    return "removed"


def use_utf8_output() -> None:
    """Print UTF-8 whatever the console code page is; Windows cannot encode the table marks."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def link_target(path: Path) -> Path | None:
    """The target of a directory link, or None for a real directory or a missing path."""
    if not os.path.lexists(path) or not (os.path.isjunction(path) or path.is_symlink()):
        return None
    return Path(os.path.realpath(path))


def same_path(left: Path | str | None, right: Path | str | None) -> bool:
    """Compare two paths for equality, ignoring case and trailing separators."""
    if not left or not right:
        return False

    def normalise(path: Path | str) -> str:
        return os.path.normcase(os.path.abspath(str(path))).rstrip("\\/").casefold()

    return normalise(left) == normalise(right)


def create_directory_link(path: Path, target: Path) -> None:
    """Create the platform's directory link: a junction on Windows, a symbolic link elsewhere."""
    if os.name == "nt":
        command = [os.environ.get("COMSPEC", "cmd.exe"), "/c", "mklink", "/J", str(path), str(target)]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if result.returncode != 0:
            raise OSError(f"mklink /J failed for '{path}': {(result.stdout + result.stderr).strip()}")
        return
    path.symlink_to(target, target_is_directory=True)


def delete_directory_link(path: Path) -> None:
    """Delete the link itself, never what it points at."""
    if os.path.isjunction(path):
        os.rmdir(path)
        return
    try:
        os.unlink(path)
    except OSError:
        os.rmdir(path)


def set_directory_link(path: Path, target: Path, force: bool) -> str:
    """Point a directory link at a target; conflict when a real directory occupies the path."""
    if os.path.lexists(path):
        current = link_target(path)
        if current is not None:
            if same_path(current, target):
                return "current"
            delete_directory_link(path)
            create_directory_link(path, target)
            return "replaced"
        if not force:
            return "conflict"
        shutil.rmtree(path)
    if not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    create_directory_link(path, target)
    return "created"


def remove_directory_link(path: Path) -> str:
    """Delete a directory link, refusing to touch a real directory."""
    if not os.path.lexists(path):
        return "absent"
    if link_target(path) is None:
        return "not-a-link"
    delete_directory_link(path)
    return "removed"


def remove_stale_agents_link(skills_directory: Path, agents_root: Path, current: Sequence[str]) -> list[str]:
    """Delete links into the clone whose skill no longer exists; links pointing elsewhere stay."""
    if not skills_directory.exists():
        return []
    roots = tuple(os.path.normcase(os.path.abspath(agents_root / name)) + os.sep for name in ("skills", "external"))
    removed = []
    for entry in sorted(skills_directory.iterdir(), key=lambda path: path.name):
        if entry.name in current:
            continue
        target = link_target(entry)
        if target is None:
            continue
        if not os.path.normcase(os.path.abspath(target)).startswith(roots):
            continue
        delete_directory_link(entry)
        removed.append(entry.name)
    return removed

# --- shared helpers end ---


RANK = {"fail": 0, "warn": 1, "pass": 2}
MARK = {"fail": "▲ **fail**", "warn": "◆ warn", "pass": "pass"}


def describe_clone(root: Path) -> str | None:
    """A short git description of the clone, or None when git cannot describe it."""
    result = subprocess.run(
        ["git", "-C", str(root), "describe", "--always", "--dirty"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    description = result.stdout.strip()
    return description if result.returncode == 0 and description else None


def verify(root: Path, targets: Sequence[ToolTarget]) -> list[tuple[str, str, str, str]]:
    """Check the clone, each tool's managed block, and every skill link."""
    results: list[tuple[str, str, str, str]] = []
    results.append(("clone", "root", "pass", str(root)))

    skills = skill_directories(root)
    if skills:
        results.append(("clone", "skills", "pass", f"{len(skills)} skills with SKILL.md"))
    else:
        results.append(("clone", "skills", "fail", "no skill directory contains SKILL.md"))

    description = describe_clone(root)
    if description:
        results.append(("clone", "git", "warn" if description.endswith("-dirty") else "pass", description))
    else:
        results.append(("clone", "git", "warn", "clone is not a git repository; it cannot be updated by pull"))

    if not targets:
        results.append(("tools", "detected", "fail", "no supported tool home directory found"))

    expected_policy = root.as_posix() + "/AGENTS.md"
    for tool in targets:
        scope = tool.id

        if not tool.instructions.exists():
            results.append((scope, "instructions", "fail", f"missing {tool.instructions}"))
        else:
            content = read_text(tool.instructions)
            if BEGIN_MARKER not in content or END_MARKER not in content:
                results.append((scope, "instructions", "fail", "managed block missing or truncated"))
            elif expected_policy not in content:
                results.append((scope, "instructions", "fail", f"block does not point at {expected_policy}"))
            elif tool.supports_import and f"@{expected_policy}" not in content:
                results.append((scope, "instructions", "fail", "policy path is present but not written as an @ import"))
            else:
                results.append((scope, "instructions", "pass", str(tool.instructions)))

        if tool.skills_dir is None:
            results.append((scope, "skills", "warn", "no user-level skills directory for this tool"))
            continue

        broken: list[str] = []
        linked = 0
        for skill in skills:
            link_path = tool.skills_dir / skill.name
            target = link_target(link_path)
            if not os.path.lexists(link_path):
                broken.append(f"{skill.name}: missing")
                continue
            if target is None:
                broken.append(f"{skill.name}: real directory, not a link")
                continue
            if not same_path(target, skill):
                broken.append(f"{skill.name}: points at {target}")
                continue
            # Reading through the link proves it actually traverses.
            if not (link_path / "SKILL.md").exists():
                broken.append(f"{skill.name}: SKILL.md unreadable through the link")
                continue
            linked += 1

        if len(broken) == len(skills):
            results.append((scope, "skills", "fail", f"0/{len(skills)} linked in {tool.skills_dir}; not installed"))
        elif broken:
            # Keep the row readable; the pattern matters more than the full list.
            rest = f" (+{len(broken) - 3} more)" if len(broken) > 3 else ""
            results.append((scope, "skills", "fail", f"{linked}/{len(skills)} linked; {'; '.join(broken[:3])}{rest}"))
        else:
            results.append((scope, "skills", "pass", f"{linked}/{len(skills)} linked in {tool.skills_dir}"))

    return results


def report(results: Sequence[tuple[str, str, str, str]]) -> int:
    """Print the result table with problems first, and return the exit code."""
    print("| Scope | Check | Status | Detail |")
    print("| --- | --- | --- | --- |")
    for scope, check, status, detail in sorted(results, key=lambda row: RANK[row[2]]):
        print(f"| {scope} | {check} | {MARK[status]} | {detail} |")
    print()

    failed = [row for row in results if row[2] == "fail"]
    warned = [row for row in results if row[2] == "warn"]
    if failed:
        print(f"{len(failed)} check(s) failed, {len(warned)} warning(s).")
        return 1
    print(f"All checks passed, {len(warned)} warning(s).")
    return 0


def main() -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agents-root", "-AgentsRoot", help="Clone to verify. Defaults to the clone holding this script.")
    parser.add_argument("--tools", "-Tools", nargs="+", metavar="ID", help="Limit to antigravity, claude, codex, copilot, deepseek, gemini, opencode. Space- or comma-separated.")
    args = parser.parse_args()
    tools = [name for value in (args.tools or []) for name in value.split(",") if name]
    try:
        root = resolve_agents_root(args.agents_root)
        return report(verify(root, tool_targets(tools)))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
