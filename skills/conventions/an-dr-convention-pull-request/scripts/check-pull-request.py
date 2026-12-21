"""Check a pull or merge request title and body against the pull request convention.

Prints a Markdown table of violations and exits 1 when there are any.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


TYPES = ("feat", "fix", "docs", "refactor", "test", "style", "chore", "build", "ci", "perf", "revert")
TITLE_MAX_LENGTH = 72
# A squash merge appends " (#N)" to the title; without N, room for four digits.
DEFAULT_NUMBER = 9999
# 'type(scope)!: ' beyond this leaves the summary too little of the title.
PREFIX_MAX_LENGTH = 20
TITLE_PATTERN = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-z0-9][a-z0-9-]*)\))?!?: (?P<summary>\S.*)$")
SECTIONS = ("Problem", "Changes", "Trade-offs", "How to verify", "Notes")
REQUIRED = ("Problem", "Changes")
# Prose or trailers that name a tool as author; a tool as the subject of the work passes.
ATTRIBUTION = re.compile(
    r"noreply@anthropic\.com|🤖|"
    r"^\s*(co-authored-by|co-developed-by|assisted-by|authored-by|generated-by|created-by)\s*:|"
    r"(generated|written|authored|created|produced|assisted)\s+(with|by)\s+(an?\s+|the\s+)?"
    r"(ai\b|a\.i\.|llm\b|agent\b|assistant\b|model\b|bot\b|"
    r"antigravity|claude|anthropic|copilot|chatgpt|gpt-|openai|gemini|cursor|codex|aider)",
    re.IGNORECASE | re.MULTILINE,
)


def merge_suffix(number: int | None) -> str:
    """The suffix a squash merge appends to the title as the commit subject."""
    return f" (#{DEFAULT_NUMBER if number is None else number})"


def warnings(title: str) -> list[str]:
    """Advice that does not fail the check: a prefix crowding out the summary."""
    match = TITLE_PATTERN.match(title)
    if not match:
        return []
    prefix = title[: len(title) - len(match["summary"])]
    if len(prefix) <= PREFIX_MAX_LENGTH:
        return []
    return [
        f"the prefix '{prefix.strip()}' takes {len(prefix)} characters; keep it within "
        f"{PREFIX_MAX_LENGTH} with a shorter scope, or omit the scope if cross-cutting"
    ]


def check(title: str, body: str, number: int | None = None) -> list[str]:
    problems: list[str] = []
    match = TITLE_PATTERN.match(title)
    if not match:
        problems.append(f"the title must read 'type(scope): summary'; got '{title}'")
    else:
        if match["type"] not in TYPES:
            problems.append(f"title type '{match['type']}' is not one of {', '.join(TYPES)}")
        if match["summary"][0].isupper():
            problems.append("the title summary starts uppercase; write it lowercase")
        if title.endswith("."):
            problems.append("the title ends with a period")
    suffix = merge_suffix(number)
    limit = TITLE_MAX_LENGTH - len(suffix)
    if len(title) > limit:
        problems.append(
            f"the title is {len(title)} characters; the limit is {limit}, leaving room for "
            f"'{suffix.strip()}' a squash merge appends"
        )
    lines = body.strip().splitlines()
    headings = [line[3:].strip() for line in lines if line.startswith("## ")]
    if not lines or lines[0].strip() != "## Problem":
        problems.append("the body opens with '## Problem'")
    for heading in headings:
        if heading not in SECTIONS:
            problems.append(f"section '{heading}' is not one of {', '.join(SECTIONS)}")
    known = [heading for heading in headings if heading in SECTIONS]
    if known != sorted(known, key=SECTIONS.index) or len(known) != len(set(known)):
        problems.append(f"sections come once each, in the order {', '.join(SECTIONS)}")
    for required in REQUIRED:
        if required not in headings:
            problems.append(f"the body needs a '## {required}' section")
    for text in (title, body):
        if found := ATTRIBUTION.search(text):
            problems.append(f"no AI attribution anywhere; found '{found.group(0).strip()}'")
    return problems


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", "-Title", required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--body", "-Body")
    source.add_argument("--body-path", "-BodyPath", type=Path)
    parser.add_argument(
        "--number", "-Number", type=int, help="the request number, for the exact squash suffix; default four digits"
    )
    args = parser.parse_args()
    if args.body_path is not None and not args.body_path.is_file():
        print(f"No body file at {args.body_path}.", file=sys.stderr)
        return 1
    body = args.body if args.body is not None else args.body_path.read_text(encoding="utf-8-sig")
    problems = check(args.title, body, args.number)
    for warning in warnings(args.title):
        print(f"Warning: {warning}.")
    if not problems:
        print("Pull request check passed.")
        return 0
    print(f"Pull request check: {len(problems)} problem(s).\n")
    print("| Problem |\n| --- |")
    for problem in problems:
        print(f"| {problem} |")
    return 1


if __name__ == "__main__":
    sys.exit(main())
