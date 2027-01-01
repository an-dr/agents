"""The checks of assets/flow.yaml: what the flow file cannot say, because only Git knows it.

Transparent-agent runs `checks.py <check>` with the state of the flow as JSON on
standard input. A check fails with the reason on standard error, or passes and
may print a JSON object, which later checks find under `data`.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

STATE_FILE = Path(".transparent-agent/progress.an-dr-agents.json")
# Work files: they change with every event, and never land.
WORK_FILES = (
    ":(glob)**/tmp-*",
    ":(glob)**/tmp-*/**",
    ":(glob)**/.tmp-*",
    ":(glob)**/.tmp-*/**",
    ":(glob)**/.transparent-agent/**",
)
NOT_WORK_FILES = (".", *(spec.replace(":(glob)", ":(exclude,glob)") for spec in WORK_FILES))
DO_NOT_MERGE = "DO-NOT-MERGE:"
REVERT_SUBJECT = re.compile(r'^(Revert "|revert(\([^)]*\))?!?: )')
REVERT_BODY = re.compile(r"^This reverts commit [0-9a-f]{7,}", re.M)


class Failed(Exception):
    """The reason, and what to do about it."""


def git(*arguments: str) -> str | None:
    """What Git prints, or None when it fails."""
    done = subprocess.run(["git", *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    return done.stdout.strip() if done.returncode == 0 else None


def current_branch() -> str:
    branch = git("branch", "--show-current")
    if branch is None:
        raise Failed("Run the workflow inside a Git repository.")
    if not branch:
        raise Failed("HEAD is detached; switch to a branch.")
    return branch


def base_branch(state: dict) -> str:
    """The branch the work returns to: as the work branch records it, else where the flow began."""
    recorded = git("config", "--get", f"branch.{current_branch()}.an-dr-base")
    return recorded or state["data"].get("base", "")


def base_ref(state: dict) -> str:
    base = base_branch(state)
    for ref in (f"refs/heads/{base}", f"refs/remotes/origin/{base}"):
        if base and git("rev-parse", "--verify", "--quiet", ref) is not None:
            return ref
    raise Failed(
        f"The base branch '{base}' exists neither locally nor on origin; "
        f"name the right one with `git config branch.{current_branch()}.an-dr-base <branch>`."
    )


def clean(_state: dict) -> None:
    changes = git("status", "--porcelain", "--", *NOT_WORK_FILES)
    if changes:
        raise Failed(f"The working tree has uncommitted changes; commit or remove them first:\n{changes}")


def base(_state: dict) -> dict:
    """The branch the work starts on is the one it returns to."""
    branch = current_branch()
    if git("rev-parse", "HEAD") is None:
        raise Failed("The repository has no commit yet; make the first one before a workflow.")
    if STATE_FILE.is_file():
        old = json.loads(STATE_FILE.read_text(encoding="utf-8-sig"))
        earlier = (old.get("sections") or {}).get("workflow") if "flow" not in old else None
        if earlier and not earlier.get("finishedAt"):
            raise Failed(
                f"{STATE_FILE.as_posix()} holds an unfinished workflow of an earlier format. Ask the user: begin anew, "
                "once the file is moved away, or carry it over by hand."
            )
    return {"base": branch}


def work_branch(state: dict) -> dict:
    """The work is on a branch of its own, which records where it returns to."""
    name = current_branch()
    base_ref(state)
    returns_to = base_branch(state)
    if name in (returns_to, state["data"].get("base")):
        raise Failed(f"'{name}' is the base; create the work branch, or switch to it.")
    git("config", f"branch.{name}.an-dr-base", returns_to)
    return {"base": returns_to}


def proposal(state: dict) -> None:
    """A change-proposal report was built since the flow began."""
    began = datetime.fromisoformat(state["log"][0]["at"].replace("Z", "+00:00")).timestamp()
    reports = Path(".tmp-ai-gen/change-proposal").glob("*.html")
    if not any(report.stat().st_mtime >= began for report in reports):
        raise Failed("There is no change-proposal report of this work under .tmp-ai-gen/; build it with an-dr-dev-write-proposal.")


def baseline(_state: dict) -> dict:
    """Where the commit of this iteration must start from."""
    return {"baseline": git("rev-parse", "HEAD") or ""}


def committed(state: dict) -> None:
    clean(state)
    if not git("log", "--format=%h", f"{state['data'].get('baseline')}..HEAD", "--", *NOT_WORK_FILES):
        raise Failed("Nothing but work files was committed since this change was verified; commit it.")


def handover(state: dict) -> None:
    """Nothing agent-only is left on the branch."""
    clean(state)
    fork = git("merge-base", base_ref(state), "HEAD")
    if not fork:
        raise Failed("The work branch shares no commit with its base.")
    for commit in (git("rev-list", "--reverse", f"{fork}..HEAD") or "").split():
        subject = git("show", "-s", "--format=%s", commit) or ""
        if subject.startswith(DO_NOT_MERGE):
            raise Failed(f"Commit {commit[:9]} ('{subject}') is marked {DO_NOT_MERGE}; drop every such commit.")
        if REVERT_SUBJECT.match(subject) or REVERT_BODY.search(git("show", "-s", "--format=%b", commit) or ""):
            raise Failed(f"Commit {commit[:9]} ('{subject}') is a revert; drop it and the commit it undoes.")
    carried = sorted({path for path in (git("log", "--format=", "--name-only", f"{fork}..HEAD", "--", *WORK_FILES) or "").splitlines() if path})
    if carried:
        raise Failed(f"Commits still carry work files ({', '.join(carried)}); strip them with an-dr-git-modify-history's strip-tmp-files.py.")


CHECKS = {
    "base": base,
    "clean": clean,
    "work-branch": work_branch,
    "proposal": proposal,
    "baseline": baseline,
    "committed": committed,
    "handover": handover,
}


def main() -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        print(f"Name one check: {', '.join(CHECKS)}.", file=sys.stderr)
        return 2
    try:
        data = CHECKS[sys.argv[1]](json.load(sys.stdin))
    except (Failed, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    if data:
        print(json.dumps(data, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
