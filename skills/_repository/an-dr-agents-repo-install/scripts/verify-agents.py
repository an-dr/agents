"""Verify a global agents install: clone health, managed instruction blocks, and skill links."""

from __future__ import annotations

import argparse
import json
import os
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
    skill_directories,
    skill_parent_directories,
    tool_targets,
    ToolTarget,
    use_utf8_output,
)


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

        if tool.skills_config is not None:
            if not tool.skills_config.is_file():
                results.append((scope, "skills", "fail", f"missing {tool.skills_config}; not installed"))
                continue
            try:
                config = json.loads(read_text(tool.skills_config))
                entries = config.get("entries", []) if isinstance(config, dict) else None
            except ValueError as error:
                results.append((scope, "skills", "fail", f"{tool.skills_config} is not valid JSON: {error}"))
                continue
            if not isinstance(entries, list):
                results.append((scope, "skills", "fail", f"{tool.skills_config}: 'entries' must be a list"))
                continue
            configured_paths = [
                entry["path"] for entry in entries if isinstance(entry, dict) and isinstance(entry.get("path"), str)
            ]
            expected_parents = skill_parent_directories(root)
            missing_roots = [
                parent.as_posix()
                for parent in expected_parents
                if not any(same_path(configured, parent) for configured in configured_paths)
            ]
            if missing_roots:
                rest = f" (+{len(missing_roots) - 3} more)" if len(missing_roots) > 3 else ""
                results.append(
                    (
                        scope,
                        "skills",
                        "fail",
                        f"{len(expected_parents) - len(missing_roots)}/{len(expected_parents)} roots in {tool.skills_config}; missing {', '.join(missing_roots[:3])}{rest}",
                    )
                )
            else:
                results.append(
                    (scope, "skills", "pass", f"{len(skills)}/{len(skills)} configured in {tool.skills_config}")
                )
            continue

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
