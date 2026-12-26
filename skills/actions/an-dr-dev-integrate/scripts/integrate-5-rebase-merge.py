"""Land a RebaseMerge pull request with the platform's rebase and merge.

--tested-commit names the commit whose CI passed. The local branch may differ
from it only in history (fixups folded, commits regrouped), never in tree: the
script refuses otherwise. When the local branch is not yet on the remote, it
force-pushes it and cancels the CI runs that push starts, because that tree has
already passed.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

from integrate_common import (
    assert_clean_tree,
    assert_feature_branch,
    assert_landable,
    current_branch,
    Failure,
    gh_available,
    git,
    local_branch_exists,
    resolve_base,
)


def tree_of(commit: str) -> str:
    """The tree a commit points at."""
    return git("rev-parse", f"{commit}^{{tree}}").strip()


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tested-commit", "-TestedCommit", required=True, help="commit whose CI passed")
    parser.add_argument("--base-branch", "-BaseBranch", default="", help="base branch (default: the branch the work started from)")
    parser.add_argument("--wip-data-skill", "-WipDataSkill", required=True, help="folder of the an-dr-ai-use-wip-data skill")
    args = parser.parse_args()
    try:
        if not gh_available():
            raise Failure("RebaseMerge needs the GitHub CLI (gh) to merge the request.")
        base = resolve_base(args.base_branch, args.wip_data_skill)
        branch = assert_feature_branch(base)
        assert_clean_tree()
        assert_landable(base, args.wip_data_skill)

        tested = git("rev-parse", args.tested_commit).strip()
        head = git("rev-parse", "HEAD").strip()
        if tree_of(tested) != tree_of(head):
            raise Failure(f"HEAD's tree differs from {args.tested_commit}'s, so its CI result does not cover HEAD. Push it and let CI run.")

        listed = subprocess.run(["gh", "run", "list", "--commit", tested, "--json", "conclusion,name"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        runs = json.loads(listed.stdout) if listed.stdout.strip() else []
        if listed.returncode != 0 or not runs:
            raise Failure(f"No CI runs found for {args.tested_commit}.")
        unpassed = [run for run in runs if run.get("conclusion") not in ("success", "skipped")]
        if unpassed:
            details = ", ".join(f"{run.get('name') or ''}={run.get('conclusion') or ''}" for run in unpassed)
            raise Failure(f"CI has not passed for {args.tested_commit}: {details}")

        git("fetch", "origin", branch)
        remote = git("rev-parse", f"origin/{branch}").strip()
        if remote != head:
            print(f"Pushing '{branch}'; its tree passed CI as {args.tested_commit}.")
            print(git("push", "--force-with-lease", "origin", branch), end="")
            # Runs register a few seconds after the push, so look for a while.
            cancelled: dict[int, bool] = {}
            for _ in range(6):
                time.sleep(5)
                started = subprocess.run(["gh", "run", "list", "--commit", head, "--json", "databaseId,status"],
                                         capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
                for run in json.loads(started.stdout) if started.stdout.strip() else []:
                    identity = run.get("databaseId")
                    if run.get("status") != "completed" and not cancelled.get(identity):
                        subprocess.run(["gh", "run", "cancel", str(identity)], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
                        cancelled[identity] = True
                        print(f"Cancelled CI run {identity}.")

        print(f"Rebase-merging '{branch}' into '{base}'...")
        if subprocess.run(["gh", "pr", "merge", branch, "--rebase", "--delete-branch"], check=False).returncode:
            raise Failure("gh pr merge failed. See the output above; nothing was merged.")
        if current_branch() != base:
            git("checkout", base)
        print(git("pull", "--ff-only", "origin", base), end="")
        if local_branch_exists(branch):
            print(git("branch", "-D", branch), end="")
        print()
        print(git("log", "--oneline", "-5"), end="")
        print(f"Integration complete. '{branch}' was rebase-merged and removed.")
    except (OSError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
