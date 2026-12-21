"""Check the branch before integration: its base, clean tree, commits, and tmp files."""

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

        print(f"Feature branch: {branch}")
        print(f"Base branch: {base}")
        print()
        print("Recent commits (check for WIPs at the tip):")
        print(git("log", "--oneline", "-6"), end="")
        print()
        print(f"Commits on '{branch}' since '{base}':")
        print(git("log", "--oneline", f"{base}..HEAD"), end="")
        print()
        tip = land_tip(base)
        if tip != git("rev-parse", "HEAD").strip():
            print(f"{DO_NOT_MERGE} commits at the tip, dropped by step 3:")
            print(git("log", "--oneline", f"{tip}..HEAD"), end="")
            print()
        print("Preconditions OK.")
    except (OSError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
