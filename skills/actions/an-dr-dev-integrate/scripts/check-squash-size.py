"""Check that squashing the branch into one commit keeps it reviewable, before a pull request is squash-merged."""

from __future__ import annotations

import argparse
import sys

from integrate_common import (
    assert_feature_branch,
    assert_squash_reviewable,
    Failure,
    git,
    MAX_COMMIT_LINES,
    resolve_base,
    squash_point,
    squash_size,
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
        assert_feature_branch(base)
        git("fetch", "origin", base)
        point = squash_point(base)
        print(f"A squash onto '{base}' would land {squash_size(point)} changed lines (maximum {MAX_COMMIT_LINES}).")
        assert_squash_reviewable(point)
    except (OSError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
