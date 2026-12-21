"""Drop the DO-NOT-MERGE commits at the tip, then fetch the base and rebase onto it."""

from __future__ import annotations

import argparse
import sys

from integrate_common import (
    assert_clean_tree,
    assert_feature_branch,
    DO_NOT_MERGE,
    Failure,
    git,
    land_tip,
    resolve_base,
)


def drop_do_not_merge(branch: str, base: str) -> None:
    """Move the branch back past its DO-NOT-MERGE tip; no other commit changes.

    The state those commits held named the base, so the base is copied to the
    branch config first for the steps that follow.
    """
    tip = land_tip(base)
    git("config", f"branch.{branch}.an-dr-base", base)
    if tip == git("rev-parse", "HEAD").strip():
        return
    dropped = git("log", "--oneline", f"{tip}..HEAD")
    git("reset", "--quiet", "--hard", tip)
    print(f"Dropped the {DO_NOT_MERGE} commits at the tip:")
    print(dropped, end="")


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-branch", "-BaseBranch", default="", help="base branch (default: the branch the work started from)")
    parser.add_argument("--wip-data-skill", "-WipDataSkill", required=True, help="folder of the an-dr-ai-use-wip-data skill")
    args = parser.parse_args()
    try:
        base = resolve_base(args.base_branch, args.wip_data_skill)
        branch = assert_feature_branch(base)
        assert_clean_tree()
        drop_do_not_merge(branch, base)

        print(f"Fetching 'origin/{base}'...")
        print(git("fetch", "origin", base), end="")
        print(f"Rebasing onto 'origin/{base}'...")
        print(git("rebase", f"origin/{base}"), end="")
        print()
        print(git("log", "--oneline", f"{base}..HEAD"), end="")
    except (OSError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
