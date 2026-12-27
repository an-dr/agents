"""Put a reference, such as the pull request, first in the Refs footer of every commit on a branch."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path


FOOTER = re.compile(r"^(BREAKING[ -]CHANGE|[A-Za-z][A-Za-z-]*): \S")
REFS = "Refs:"


class GitError(Exception):
    """A Git operation that cannot continue."""


def git(*arguments: str) -> str:
    result = subprocess.run(["git", *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if result.returncode != 0:
        raise GitError(result.stderr.strip() or f"git {' '.join(arguments)} exited {result.returncode}.")
    return result.stdout.strip()


def with_reference(message: str, reference: str) -> str:
    """The message with the reference leading its Refs footer."""
    lines = message.rstrip().split("\n")
    start = len(lines)
    while start > 1 and FOOTER.match(lines[start - 1]):
        start -= 1
    # Footers are a paragraph of their own; anything else is the body.
    if start == len(lines) or lines[start - 1].strip():
        return "\n".join([*lines, "", f"{REFS} {reference}"]) + "\n"
    footers = lines[start:]
    others = []
    for line in footers:
        if line.startswith(REFS):
            others += [item.strip() for item in line[len(REFS):].split(",")]
    kept = [line for line in footers if not line.startswith(REFS)]
    references = [reference, *(item for item in others if item and item != reference)]
    return "\n".join([*lines[:start], *kept, f"{REFS} {', '.join(references)}"]) + "\n"


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, help="as the platform links it: '#44', '!123', or a link")
    parser.add_argument("--range", required=True, help="the base; every commit after the merge base with it is changed")
    parser.add_argument("--commit-message-skill", required=True, type=Path, help="folder of an-dr-convention-commit")
    args = parser.parse_args()
    reference = args.reference.strip()
    if not reference or re.search(r"[\s,]", reference):
        print(f"--reference takes one reference without spaces or commas; got '{args.reference}'.", file=sys.stderr)
        return 1
    try:
        base = git("merge-base", args.range, "HEAD")
        commits = git("rev-list", "--reverse", f"{base}..HEAD").split()
        if not commits:
            raise GitError(f"No commits after '{args.range}'.")
        messages = {commit: git("show", "-s", "--format=%B", commit) for commit in commits}
        changed = {
            commit: new for commit, old in messages.items() if (new := with_reference(old, reference)).strip() != old.strip()
        }
        if not changed:
            print(f"Every commit already leads its {REFS} with {reference}; nothing changed.")
            return 0
        with tempfile.TemporaryDirectory(prefix="add-reference-") as directory:
            for commit, message in changed.items():
                (Path(directory) / f"{commit}.txt").write_text(message, encoding="utf-8", newline="")
            rewrite = Path(__file__).resolve().with_name("rewrite-messages.py")
            return subprocess.run(
                [sys.executable, str(rewrite), "--message-directory", directory, "--range", base,
                 "--commit-message-skill", str(args.commit_message_skill)],
                check=False,
            ).returncode
    except (OSError, GitError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
