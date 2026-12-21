"""Rebuild the feature branch as the logical commits a JSON plan names, for the Regroup mode.

The plan is a JSON file:

    { "commits": [ { "message": "<commit message>", "paths": ["dir", "file"] } ] }

Commits are made in plan order from the branch's final tree; each stages its
paths with `git add -A`. Every message is checked before anything is touched,
the branch is kept under a backup ref, and any failure restores it. The result
must hold exactly the original tree.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from integrate_common import (
    assert_clean_tree,
    assert_feature_branch,
    check_message,
    DO_NOT_MERGE,
    Failure,
    git,
    git_status,
    land_tip,
    resolve_base,
    squash_point,
)


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plan", "-Plan", required=True, help="JSON plan of the commits to build")
    parser.add_argument("--commit-message-skill", "-CommitMessageSkill", required=True, help="folder of the an-dr-convention-commit skill")
    parser.add_argument("--base-branch", "-BaseBranch", default="", help="base branch (default: the branch the work started from)")
    parser.add_argument("--wip-data-skill", "-WipDataSkill", required=True, help="folder of the an-dr-ai-use-wip-data skill")
    args = parser.parse_args()
    try:
        base = resolve_base(args.base_branch, args.wip_data_skill)
        branch = assert_feature_branch(base)
        assert_clean_tree()
        if land_tip(base) != git("rev-parse", "HEAD").strip():
            raise Failure(f"The branch ends in {DO_NOT_MERGE} commits; run integrate-3-rebase.py to drop them first.")

        plan = json.loads(Path(args.plan).read_text(encoding="utf-8-sig"))
        commits = plan.get("commits") or []
        if not commits:
            raise Failure(f"The plan '{args.plan}' lists no commits.")

        # A message rejected halfway would leave its group staged for the next
        # commit, so every message passes before the history is touched.
        rejected = 0
        for number, entry in enumerate(commits, start=1):
            message = entry.get("message") if isinstance(entry, dict) else None
            if not message or not entry.get("paths"):
                raise Failure(f"Plan commit {number} needs a message and at least one path.")
            rejected += bool(check_message(args.commit_message_skill, entry["message"], f"Plan commit {number} message check:"))
        if rejected:
            raise Failure("A plan message breaks the commit message format; nothing was regrouped.")

        point = squash_point(base)
        tree = git("rev-parse", "HEAD^{tree}").strip()
        backup = f"backup/{branch}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        git("branch", backup, "HEAD")
        print(f"Kept the branch as '{backup}'.")

        try:
            git("reset", "--mixed", "--quiet", point)
            for number, entry in enumerate(commits, start=1):
                git("add", "-A", "--", *entry["paths"])
                if git_status("diff", "--cached", "--quiet") == 0:
                    raise Failure(f"Plan commit {number} stages nothing; its paths hold no change, or an earlier commit took them.")
                git("commit", "--quiet", "-m", entry["message"])
            left = git("status", "--porcelain")
            if left.strip():
                uncovered = "\n".join(left.splitlines())
                raise Failure(f"No plan commit covers:\n{uncovered}")
            result = git("rev-parse", "HEAD^{tree}").strip()
            if result != tree:
                raise Failure("The regrouped tree differs from the original.")
        except Exception as error:
            # Restored exactly, so the backup holds nothing the branch does not.
            git_status("reset", "--hard", "--quiet", backup)
            git_status("branch", "-D", "--quiet", backup)
            raise Failure(f"Regrouping failed and the branch was restored as it was: {error}") from error

        print(f"Rebuilt '{branch}' as {len(commits)} commits with its tree unchanged:")
        print(git("log", "--oneline", f"{point}..HEAD"), end="")
    except (OSError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
