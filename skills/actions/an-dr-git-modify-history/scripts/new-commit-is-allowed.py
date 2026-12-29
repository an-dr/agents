"""Allow an agent's next commit, or refuse it because the progress it reports is outdated.

Reads `.transparent-agent/progress.json` of the repository, by the Transparent
Agent standard, and of the repositories that hold it as a submodule: the nearest
running work counts. Exits 0 when the commit may be made and 1 when it may not.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


PROGRESS = ".transparent-agent/progress.json"
MAX_AGE = timedelta(minutes=15)
# The standard writes RFC 3339 in UTC; fractions of a second do not matter here.
TIME = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(?:Z|\+00:00)")
STATES = ("working", "waiting", "finished")


class Unreadable(Exception):
    """A progress file that does not say how current it is."""


def git_folder(folder: Path, option: str) -> Path | None:
    """The folder `git rev-parse <option>` prints, or None when there is none."""
    result = subprocess.run(
        ["git", "rev-parse", option], cwd=folder, capture_output=True, encoding="utf-8", errors="replace", check=False
    )
    text = result.stdout.strip()
    return Path(text) if result.returncode == 0 and text else None


def repositories(folder: Path) -> list[Path]:
    """The repository of the folder, then each one that holds the previous as a submodule."""
    found = []
    root = git_folder(folder, "--show-toplevel")
    while root is not None:
        found.append(root)
        root = git_folder(root, "--show-superproject-working-tree")
    return found


def read_progress(path: Path) -> dict | None:
    """The reported work, or None when there is no file."""
    try:
        progress = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise Unreadable(str(error)) from error
    if not isinstance(progress, dict) or progress.get("state") not in STATES:
        raise Unreadable("it has no valid `state`")
    return progress


def age_of(progress: dict, now: datetime) -> timedelta:
    """How long ago the work was last reported."""
    match = TIME.fullmatch(str(progress.get("updatedAt")))
    try:
        if match is None:
            raise ValueError
        return now - datetime.fromisoformat(match[1]).replace(tzinfo=timezone.utc)
    except ValueError:
        raise Unreadable("it has no valid `updatedAt`") from None


def refusal(path: Path, progress: dict, age: timedelta) -> str:
    """What is outdated, and how the agent goes on."""
    step = next(
        (part.get("name") for part in progress.get("plan") or [] if isinstance(part, dict) and part.get("state") == "current"),
        None,
    )
    lines = [
        f"The progress is outdated: last reported {int(age.total_seconds() // 60)} min ago, the limit is {int(MAX_AGE.total_seconds() // 60)}.",
        f"File: {path}",
        f"Task: {progress.get('task')}",
    ]
    if step:
        lines.append(f"Current step: {step}")
    lines += [
        f"Reported by: {progress.get('agent') or 'no name recorded'}",
        "",
        "Bring it up to date with whatever reports this work (its workflow's controller, else the transparent-agent skill), then commit again:",
        "- the step is done: complete it, so the next one begins;",
        "- the step still runs: say what happens in it now;",
        "- the name above is not your tool's: take the work over under your own name.",
        "When this is not the work you are doing, ask the user what to do with it. Never edit the file by hand.",
    ]
    return "\n".join(lines)


def problem(folder: Path, now: datetime) -> str | None:
    """Why the commit may not be made, or None when it may."""
    for root in repositories(folder):
        path = root / PROGRESS
        try:
            progress = read_progress(path)
            if progress is None or progress["state"] == "finished":
                continue
            if progress["state"] == "waiting":
                return None  # a person may answer the next day
            age = age_of(progress, now)
        except Unreadable as error:
            return f"The progress file {path} cannot be read: {error}.\nTell the user; do not delete it."
        return refusal(path, progress, age) if age > MAX_AGE else None
    return None


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    argparse.ArgumentParser(description=__doc__).parse_args()
    found = problem(Path.cwd(), datetime.now(timezone.utc))
    if found:
        print(found, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
