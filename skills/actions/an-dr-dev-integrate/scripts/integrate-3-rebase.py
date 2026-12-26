"""Verify the branch is handed over and clean, then fetch the base and rebase onto it."""

from __future__ import annotations

import argparse
import sys

from integrate_common import (
    assert_clean_tree,
    assert_feature_branch,
    assert_landable,
    Failure,
    git,
    resolve_base,
)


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
        assert_landable(base, args.wip_data_skill)
        git("config", f"branch.{branch}.an-dr-base", base)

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
