"""What the integrate scripts share: running Git, finding the base, and what of a branch lands."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


# Work files: any file or folder whose name starts with tmp- or .tmp-, and
# everything in .transparent-agent/, at any depth. They may travel on a branch and never land.
TMP_PATHSPEC = (":(glob)**/tmp-*", ":(glob)**/tmp-*/**", ":(glob)**/.tmp-*", ":(glob)**/.tmp-*/**",
                ":(glob)**/.transparent-agent/**")
# Subject prefix of commits that never land: the handover keeps the workflow
# state in one at the tip, and step 3 drops them before anything lands.
DO_NOT_MERGE = "DO-NOT-MERGE:"
REVERT_SUBJECT = re.compile(r'^(Revert "|revert(\([^)]*\))?!?: )')
REVERT_BODY = re.compile(r"^This reverts commit [0-9a-f]{7,}", re.M)
EXCLUDE_TMP = tuple(spec.replace(":(glob)", ":(exclude,glob)") for spec in TMP_PATHSPEC)
# The most changed lines one commit may hold under an-dr-convention-commit. A squash
# writes one commit, so the whole branch must fit; lock files are not counted.
MAX_COMMIT_LINES = 1000
EXCLUDE_LOCK_FILES = tuple(f":(exclude,glob)**/{name}" for name in (
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "Cargo.lock", "poetry.lock", "uv.lock", "go.sum", "*.lock"))


class Failure(Exception):
    """A step cannot go on."""


def git(*arguments: str) -> str:
    """Run Git and raise with its captured output on any nonzero exit."""
    result = subprocess.run(["git", *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    sys.stderr.write(result.stderr)
    if result.returncode:
        raise Failure(f"git {' '.join(arguments)} failed with exit code {result.returncode}. See Git output above.")
    return result.stdout


def git_status(*arguments: str) -> int:
    """Run Git for its exit code only."""
    return subprocess.run(["git", *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False).returncode


def git_tolerant(*arguments: str) -> tuple[int, str]:
    """Run Git where a nonzero exit is an answer rather than an error."""
    result = subprocess.run(["git", *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    return result.returncode, result.stdout


def land_tip(base: str) -> str:
    """The commit the branch lands at: HEAD without its trailing DO-NOT-MERGE commits.

    Refuses a branch that carries a revert, a DO-NOT-MERGE commit below work
    that lands, one that changes anything but work files, or a work file in a
    commit that lands: the handover leaves none of these, so each means the
    branch was not handed over cleanly.
    """
    merge_base = git("merge-base", base, "HEAD").strip()
    commits = git("rev-list", "--reverse", f"{merge_base}..HEAD").split()
    for commit in commits:
        subject = git("show", "-s", "--format=%s", commit).strip()
        if REVERT_SUBJECT.match(subject) or REVERT_BODY.search(git("show", "-s", "--format=%b", commit)):
            raise Failure(f"Commit {commit[:9]} ('{subject}') is a revert; a branch with reverts does not land. "
                          "Drop the revert and the commit it undoes, then integrate again.")
    marked = [git("show", "-s", "--format=%s", commit).startswith(DO_NOT_MERGE) for commit in commits]
    keep = len(commits)
    while keep and marked[keep - 1]:
        keep -= 1
    if any(marked[:keep]):
        raise Failure(f"A {DO_NOT_MERGE} commit sits below work that lands; move it to the tip or drop it.")
    for commit in commits[keep:]:
        if git("diff", "--name-only", f"{commit}^", commit, "--", ".", *EXCLUDE_TMP).strip():
            raise Failure(f"Commit {commit[:9]} is marked {DO_NOT_MERGE} but changes files beyond work files; "
                          "move that work into a commit that lands.")
    if not keep:
        raise Failure("The branch holds nothing but DO-NOT-MERGE commits; there is nothing to land.")
    tip = commits[keep - 1]
    carried = sorted({p for p in git("log", "--format=", "--name-only", f"{merge_base}..{tip}", "--", *TMP_PATHSPEC).splitlines() if p})
    if carried:
        raise Failure(f"Commits that land carry work files ({', '.join(carried)}); a handover strips them with "
                      "an-dr-git-modify-history's strip-tmp-files.py.")
    return tip


def local_branch_exists(branch: str) -> bool:
    """Report whether a local branch exists."""
    return git_status("show-ref", "--verify", "--quiet", f"refs/heads/{branch}") == 0


def current_branch() -> str:
    """Return the checked-out branch and reject a detached HEAD."""
    branch = git("branch", "--show-current").strip()
    if not branch:
        raise Failure("Integration operations require a checked-out branch, not detached HEAD.")
    return branch


def workflow_base_branch(wip_data_skill: str) -> str:
    """workflow.baseBranch of the state, read through an-dr-ai-use-wip-data; empty when absent."""
    script = Path(wip_data_skill) / "scripts" / "wip.py"
    if not script.is_file():
        raise Failure(f"--wip-data-skill must be an-dr-ai-use-wip-data's folder; '{script}' does not exist.")
    result = subprocess.run(
        [sys.executable, str(script), "get", "--section", "workflow", "--field", "baseBranch", "--reader", "an-dr-dev-integrate"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    text = (result.stdout if result.returncode == 0 else "").strip()
    value = json.loads(text) if text else None
    return "" if value is None else str(value)


def resolve_base(requested: str, wip_data_skill: str) -> str:
    """Resolve an explicit base, the base the work started from, or the repository default branch."""
    if requested:
        if not local_branch_exists(requested):
            raise Failure(f"Local base branch '{requested}' does not exist.")
        return requested

    # The branch the work started from: the handed-over state names it, and
    # step 3 copies it to the branch config before it drops that state.
    from_state = workflow_base_branch(wip_data_skill)
    if from_state and local_branch_exists(from_state):
        return from_state
    current = git_tolerant("branch", "--show-current")[1].strip()
    if current:
        recorded = git_tolerant("config", "--get", f"branch.{current}.an-dr-base")[1].strip()
        if recorded and local_branch_exists(recorded):
            return recorded

    code, remote_head = git_tolerant("symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
    if code == 0 and remote_head.strip():
        candidate = re.sub(r"^origin/", "", remote_head.strip().splitlines()[0])
        if local_branch_exists(candidate):
            return candidate
    for candidate in ("main", "master", "trunk"):
        if local_branch_exists(candidate):
            return candidate
    raise Failure("Cannot detect the base branch. Pass --base-branch explicitly.")


def assert_feature_branch(base: str) -> str:
    """Verify that HEAD is a feature branch and return its name."""
    branch = current_branch()
    if branch == base:
        raise Failure(f"Already on base branch '{base}'. Switch to the feature branch first.")
    return branch


def assert_clean_tree() -> None:
    """Reject tracked, staged, and untracked working-tree changes; untracked tmp files are work files."""
    if git("status", "--porcelain", "--", ".", *EXCLUDE_TMP).strip():
        raise Failure("Working tree is not clean. Commit or stash changes first.")


def squash_point(base: str) -> str:
    """Return the commit the branch's own work starts from."""
    point = git("merge-base", f"origin/{base}", "HEAD").strip()
    if not point:
        raise Failure(f"Cannot locate the merge base of 'origin/{base}' and HEAD.")
    return point


def squash_size(point: str) -> int:
    """Count the changed lines one commit squashing point..HEAD would hold, without work and lock files."""
    output = git("diff", "--numstat", point, "HEAD", "--", ".", *EXCLUDE_TMP, *EXCLUDE_LOCK_FILES)
    total = 0
    for line in output.splitlines():
        added, deleted, _ = line.split("\t", 2)
        # Binary files show "-"; they have no lines to read.
        total += (int(added) if added.isdigit() else 0) + (int(deleted) if deleted.isdigit() else 0)
    return total


def assert_squash_reviewable(point: str) -> None:
    """Refuse a squash whose one commit would be too large for a person to review."""
    size = squash_size(point)
    if size > MAX_COMMIT_LINES:
        raise Failure(
            f"A squash would land one commit of {size} changed lines, over the {MAX_COMMIT_LINES}-line maximum "
            "of an-dr-convention-commit. Land the branch as reviewable commits instead: Commits, Regroup, "
            "or the platform's rebase or merge method.")


def check_message(commit_message_skill: str, message: str, label: str) -> int:
    """Run commit-message's public check-message script and return its exit code."""
    folder = Path(commit_message_skill) / "scripts"
    python_checker = folder / "check-message.py"
    powershell_checker = folder / "check-message.ps1"
    if python_checker.is_file():
        command = [sys.executable, str(python_checker), "--message", message, "--label", label, "--quiet"]
    elif powershell_checker.is_file():
        # The convention still ships its checker in PowerShell; run that until it is ported.
        command = ["pwsh", "-NoProfile", "-NonInteractive", "-File", str(powershell_checker), "-Message", message, "-Label", label, "-Quiet"]
    else:
        raise Failure("--commit-message-skill must be the commit-message folder; 'scripts/check-message.py' or 'scripts/check-message.ps1' is missing.")
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    return result.returncode


def assert_ancestor(ancestor: str, descendant: str) -> None:
    """Verify that one commit is an ancestor of another."""
    if git_status("merge-base", "--is-ancestor", ancestor, descendant):
        raise Failure(f"'{ancestor}' is not an ancestor of '{descendant}'.")


def assert_landable(base: str) -> None:
    """Refuse a branch that still carries anything that must not land."""
    if land_tip(base) != git("rev-parse", "HEAD").strip():
        raise Failure(f"The branch still ends in {DO_NOT_MERGE} commits; run integrate-3-rebase.py first.")


def gh_available() -> bool:
    """Report whether the GitHub CLI is available."""
    return shutil.which("gh") is not None


def run_step(name: str, arguments: list[str]) -> int:
    """Run a step script next to this one, in a fresh Python process, and return its exit code."""
    script = Path(__file__).resolve().parent / name
    return subprocess.run([sys.executable, str(script), *arguments], check=False).returncode
