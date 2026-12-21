"""Squash every commit after a given commit into one, with a checked message."""

from __future__ import annotations

import argparse
import sys

from integrate_common import (
    assert_ancestor,
    assert_clean_tree,
    assert_feature_branch,
    assert_squash_reviewable,
    check_message,
    DO_NOT_MERGE,
    Failure,
    git,
    land_tip,
    resolve_base,
)


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hash", "-Hash", required=True, help="commit before the first commit to squash")
    parser.add_argument("--message", "-Message", required=True, help="subject of the squashed commit")
    parser.add_argument("--commit-message-skill", "-CommitMessageSkill", required=True, help="folder of the an-dr-convention-commit skill")
    parser.add_argument("--base-branch", "-BaseBranch", default="", help="base branch (default: the branch the work started from)")
    parser.add_argument("--wip-data-skill", "-WipDataSkill", required=True, help="folder of the an-dr-ai-use-wip-data skill")
    args = parser.parse_args()
    try:
        base = resolve_base(args.base_branch, args.wip_data_skill)
        assert_feature_branch(base)
        assert_clean_tree()
        if land_tip(base) != git("rev-parse", "HEAD").strip():
            raise Failure(f"The branch ends in {DO_NOT_MERGE} commits; run integrate-3-rebase.py to drop them first.")
        git("rev-parse", "--verify", f"{args.hash}^{{commit}}")
        assert_ancestor(args.hash, "HEAD")
        assert_squash_reviewable(args.hash)

        # The squashed commit is delivered history, so it obeys the commit message format.
        if check_message(args.commit_message_skill, args.message, "Squash message check:"):
            raise Failure("The squash message breaks the commit message format; nothing was squashed.")

        print(f"Squashing commits after '{args.hash}' into one commit...")
        git("reset", "--soft", args.hash)
        print(git("commit", "-m", args.message), end="")
        print()
        print(git("log", "--oneline", "-6"), end="")
    except (OSError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
