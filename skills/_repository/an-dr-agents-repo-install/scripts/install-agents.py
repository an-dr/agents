"""Install this agents clone globally: managed instruction blocks and one link per skill."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from agents_install import (
    BEGIN_MARKER,
    END_MARKER,
    link_target,
    read_text,
    resolve_agents_root,
    same_path,
    SELF,
    skill_directories,
    tool_targets,
    ToolTarget,
    use_utf8_output,
)


BLOCK_PATTERN = re.compile(re.escape(BEGIN_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL)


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


def fetch_submodules(root: Path) -> None:
    """Bring the skills this clone takes from other repositories, at the commits it pins.

    One that is checked out already stays as it is: it may hold work in progress.
    """
    if not (root / ".gitmodules").is_file():
        return
    listed = subprocess.run(
        ["git", "-C", str(root), "config", "--file", ".gitmodules", "--get-regexp", r"\.path$"],
        capture_output=True, encoding="utf-8", errors="replace", check=False,
    )
    paths = [line.split(" ", 1)[1] for line in listed.stdout.splitlines()]
    missing = [path for path in paths if not (root / path).is_dir() or not any((root / path).iterdir())]
    if not missing:
        return
    print(f"Fetching {', '.join(missing)}")
    result = subprocess.run(
        ["git", "-C", str(root), "submodule", "update", "--init", "--", *missing],
        capture_output=True, encoding="utf-8", errors="replace", check=False,
    )
    if result.returncode != 0:
        raise OSError(
            f"Skills that this clone depends on could not be fetched: {result.stderr.strip()}\n"
            f"Run `git -C {root} submodule update --init`, then install again."
        )


def install(root: Path, targets: Sequence[ToolTarget], args: argparse.Namespace) -> int:
    """Write or remove the blocks and links for every target tool."""
    if not args.uninstall and not args.skip_skills:
        fetch_submodules(root)
    skills = skill_directories(root)
    conflicts: list[str] = []

    print(f"Agents root: {root}")
    print(f"Tools: {', '.join(target.name for target in targets)}")
    print()

    for tool in targets:
        print(f"## {tool.name}")

        if args.uninstall:
            print(f"  instructions  {remove_managed_block(tool.instructions)}  {tool.instructions}")
        else:
            block = build_block(root, tool.supports_import)
            print(f"  instructions  {set_managed_block(tool.instructions, block)}  {tool.instructions}")

        if args.skip_skills:
            print("  skills        skipped")
            print()
            continue
        if tool.skills_dir is None:
            print("  skills        unsupported  (no user-level skills directory for this tool)")
            print()
            continue

        counts: dict[str, int] = {}
        for skill in skills:
            link_path = tool.skills_dir / skill.name
            if args.uninstall:
                state = remove_directory_link(link_path)
            else:
                state = set_directory_link(link_path, skill, args.force)
            if state in ("conflict", "not-a-link"):
                conflicts.append(f"{tool.name}: {link_path} exists as a real directory ({state}).")
            counts[state] = counts.get(state, 0) + 1
        if not args.uninstall:
            stale = remove_stale_agents_link(tool.skills_dir, root, [skill.name for skill in skills])
            if stale:
                counts["stale-removed"] = len(stale)
                print(f"  pruned        {', '.join(stale)}")
        summary = " ".join(f"{key}={counts[key]}" for key in sorted(counts))
        print(f"  skills        {summary}  ->  {tool.skills_dir}")
        print()

    if conflicts:
        print("## Conflicts")
        for conflict in conflicts:
            print(f"  {conflict}")
        print()
        print("Resolve each conflict by hand, or re-run with --force to replace the directory.")
        return 2

    verb = "Uninstall" if args.uninstall else "Install"
    print(f"{verb} complete. Verify with:")
    print(f"  python {SELF.parent / 'verify-agents.py'}")
    return 0


def main() -> int:
    use_utf8_output()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agents-root", "-AgentsRoot", help="Clone to install from. Defaults to the clone holding this script.")
    parser.add_argument("--tools", "-Tools", nargs="+", metavar="ID", help="Limit to antigravity, claude, codex, copilot, deepseek, gemini, opencode. Space- or comma-separated.")
    parser.add_argument("--skip-skills", "-SkipSkills", action="store_true", help="Write instruction blocks only, no links.")
    parser.add_argument("--force", "-Force", action="store_true", help="Replace a real directory occupying a skill link path.")
    parser.add_argument("--uninstall", "-Uninstall", action="store_true", help="Remove the managed blocks and the links.")
    args = parser.parse_args()
    tools = [name for value in (args.tools or []) for name in value.split(",") if name]
    try:
        root = resolve_agents_root(args.agents_root)
        targets = tool_targets(tools)
        if not targets:
            print("No supported tool found. Pass --tools to install for a tool whose home directory does not exist yet.", file=sys.stderr)
            return 1
        return install(root, targets, args)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
