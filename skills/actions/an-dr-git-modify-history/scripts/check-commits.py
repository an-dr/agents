"""List every commit after a base with its size and what in it needs a look before it lands."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys

# The sizes of an-dr-convention-commit, in changed lines without lock files.
SMALL_COMMIT_LINES = 100
MAX_COMMIT_LINES = 1000
LOCK_FILE = re.compile(r"(^|/)(package-lock\.json|pnpm-lock\.yaml|go\.sum|[^/]*\.lock)$")
# Work files travel on a branch and never land.
WORK_FILE = re.compile(r"(^|/)(\.?tmp-|\.transparent-agent/)")
DO_NOT_MERGE = "DO-NOT-MERGE:"
REVERT_SUBJECT = re.compile(r'^(Revert "|revert(\([^)]*\))?!?: )')
REVERT_BODY = re.compile(r"^This reverts commit [0-9a-f]{7,}", re.M)
UNFINISHED = re.compile(r"^(fixup!|squash!|amend!|\[?wip\b)", re.I)


class GitError(Exception):
    """A Git operation that cannot continue."""


def git(*arguments: str) -> str:
    """Runs Git and raises with its message on any nonzero exit."""
    result = subprocess.run(["git", *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if result.returncode:
        raise GitError(f"git {' '.join(arguments)} failed: {result.stderr.strip()}")
    return result.stdout


def changed_paths(commit: str) -> list[str]:
    """Each path a commit touches; without renames, both ends of a move are listed."""
    # -z keeps unusual names whole.
    records = git("show", "--first-parent", "--format=", "--name-only", "--no-renames", "-z", commit).split("\0")
    return [path for record in records if (path := record.lstrip("\n"))]


def moved_lines(commit: str) -> int:
    """Changed lines with renames detected, which is how a person reads a move."""
    total = 0
    paths = git("show", "--first-parent", "--format=", "--numstat", "-M", commit).splitlines()
    for line in paths:
        if line.count("\t") >= 2:
            added, deleted, path = line.split("\t", 2)
            if not LOCK_FILE.search(path.rstrip("}")):
                total += sum(int(count) for count in (added, deleted) if count != "-")
    return total


def inspect(commit: str, at_tip: bool) -> tuple[int, list[str], list[str]]:
    """One commit's size, its problems, and the questions a reader has to answer."""
    message = git("show", "-s", "--format=%B", commit)
    subject = message.split("\n", 1)[0]
    lines = moved_lines(commit)
    problems, questions = [], []
    if subject.startswith(DO_NOT_MERGE):
        if not at_tip:
            problems.append("DO-NOT-MERGE below work that lands")
        return lines, problems, questions
    if REVERT_SUBJECT.match(subject) or REVERT_BODY.search(message):
        problems.append("revert")
    if UNFINISHED.match(subject):
        problems.append("unfinished commit")
    if any(WORK_FILE.search(path) for path in changed_paths(commit)):
        problems.append("carries a work file")
    if len(git("show", "-s", "--format=%P", commit).split()) > 1:
        questions.append("merge commit")
    if lines > MAX_COMMIT_LINES:
        questions.append(f"over {MAX_COMMIT_LINES} lines: one mechanical change, or split it?")
    elif lines <= SMALL_COMMIT_LINES:
        questions.append("small: complete on its own, or part of another commit?")
    return lines, problems, questions


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="the branch or commit the work starts from")
    parser.add_argument("--head", default="HEAD", help="the last commit to list (default: HEAD)")
    args = parser.parse_args()
    try:
        merge_base = git("merge-base", args.base, args.head).strip()
        commits = git("rev-list", "--reverse", "--topo-order", f"{merge_base}..{args.head}").split()
        subjects = [git("show", "-s", "--format=%s", commit).strip() for commit in commits]
        # Only trailing DO-NOT-MERGE commits are in their place.
        landing = len(commits)
        while landing and subjects[landing - 1].startswith(DO_NOT_MERGE):
            landing -= 1
        rows = [(commit, subject, *inspect(commit, index >= landing))
                for index, (commit, subject) in enumerate(zip(commits, subjects))]
    except GitError as error:
        print(error, file=sys.stderr)
        return 2
    if not rows:
        print(f"No commits after '{args.base}'.")
        return 0
    print("| # | Commit | Lines | Subject | Problem | Look at |\n| ---: | --- | ---: | --- | --- | --- |")
    for number, (commit, subject, lines, problems, questions) in enumerate(rows, 1):
        cell = subject.replace("|", "\\|")
        print(f"| {number} | {commit[:9]} | {lines} | {cell} | {'; '.join(problems)} | {'; '.join(questions)} |")
    small = sum(row[2] <= SMALL_COMMIT_LINES for row in rows[:landing])
    large = sum(row[2] > MAX_COMMIT_LINES for row in rows[:landing])
    broken = sum(bool(row[3]) for row in rows)
    print(f"\n{len(rows)} commit(s): {small} up to {SMALL_COMMIT_LINES} lines, {large} over {MAX_COMMIT_LINES}, {broken} with a problem.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
