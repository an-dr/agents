"""Check a CHANGELOG.md against the Common Changelog format of this convention.

Prints a Markdown table of problems and exits 1 when there are any.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


GROUPS = ("Changed", "Added", "Removed", "Fixed")
RELEASE = re.compile(r"^## \[(?P<version>\d+\.\d+\.\d+)\] - (?P<date>\d{4}-\d{2}-\d{2})$")
UNRELEASED = "## [Unreleased]"
DEFINITION = re.compile(r"^\[(?P<version>\d+\.\d+\.\d+|Unreleased)\]: \S+$")
REFERENCE = re.compile(r"\(\[`?[0-9a-f]{7,40}`?\]\([^)]+\)|\(\[#\d+\]\([^)]+\)")
NOTICE = re.compile(r"^([_*])[^_*].*[^_*]\1$")


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def check(text: str) -> list[tuple[int, str]]:
    problems: list[tuple[int, str]] = []
    lines = text.splitlines()
    if not lines or lines[0] != "# Changelog":
        problems.append((1, "the file must start with '# Changelog'"))
    versions: list[str] = []
    defined: set[str] = set()
    group_index = -1
    in_release = False
    seen_group = False
    unreleased = False
    for number, line in enumerate(lines, start=1):
        if number == 1 or not line.strip():
            continue
        if match := DEFINITION.match(line):
            defined.add(match["version"])
            continue
        if line == UNRELEASED:
            if versions or unreleased:
                problems.append((number, "an Unreleased section comes once, before every release"))
            unreleased = True
            in_release, seen_group, group_index = True, False, -1
            continue
        if line.startswith("## "):
            match = RELEASE.match(line)
            if not match:
                problems.append((number, "a release heading is '## [VERSION] - YYYY-MM-DD' or '## [Unreleased]'"))
                in_release = False
                continue
            versions.append(match["version"])
            in_release, seen_group, group_index = True, False, -1
            continue
        if not in_release:
            problems.append((number, "only an Unreleased section and releases may follow '# Changelog'; no introduction"))
            continue
        if line.startswith("### "):
            name = line[4:].strip()
            if name not in GROUPS:
                problems.append((number, f"group '{name}' is not one of {', '.join(GROUPS)}"))
                continue
            if GROUPS.index(name) <= group_index:
                problems.append((number, f"group '{name}' is out of order; use {', '.join(GROUPS)}"))
            group_index = max(group_index, GROUPS.index(name))
            seen_group = True
            continue
        if line.startswith("- "):
            if not seen_group:
                problems.append((number, "an entry belongs under a change group"))
            elif not REFERENCE.search(line):
                problems.append((number, "an entry needs a linked commit or pull request reference"))
            continue
        if NOTICE.match(line) and not seen_group:
            continue
        problems.append((number, "a release holds only one notice and change groups with '- ' entries"))
    if versions != sorted(versions, key=version_key, reverse=True):
        problems.append((0, "releases must be ordered latest version first"))
    if len(versions) != len(set(versions)):
        problems.append((0, "a version appears in more than one release"))
    if unreleased and "Unreleased" not in defined:
        problems.append((0, "the Unreleased section has no '[Unreleased]: <url>' reference definition"))
    for version in versions:
        if version not in defined:
            problems.append((0, f"release {version} has no '[{version}]: <url>' reference definition"))
    return problems


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", "-Path", type=Path, default=Path("CHANGELOG.md"))
    args = parser.parse_args()
    if not args.path.is_file():
        print(f"No changelog at {args.path}.", file=sys.stderr)
        return 1
    problems = check(args.path.read_text(encoding="utf-8-sig"))
    if not problems:
        print(f"Changelog check passed: {args.path}.")
        return 0
    print(f"Changelog check: {len(problems)} problem(s).\n")
    print("| Line | Problem |\n| ---: | --- |")
    for number, problem in problems:
        print(f"| {number or '—'} | {problem} |")
    return 1


if __name__ == "__main__":
    sys.exit(main())
