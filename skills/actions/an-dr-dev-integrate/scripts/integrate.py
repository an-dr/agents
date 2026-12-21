"""Interactive integration. Always asks which mode to use.

Regroup needs a plan, so it is run through the step scripts instead.
"""

from __future__ import annotations

import argparse
import sys

from integrate_common import (
    Failure,
    resolve_base,
    run_step,
)


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--commit-message-skill", "-CommitMessageSkill", required=True, help="folder of the an-dr-convention-commit skill")
    parser.add_argument("--base-branch", "-BaseBranch", default="", help="base branch (default: the branch the work started from)")
    parser.add_argument("--wip-data-skill", "-WipDataSkill", required=True, help="folder of the an-dr-ai-use-wip-data skill")
    args = parser.parse_args()
    try:
        base = resolve_base(args.base_branch, args.wip_data_skill)
        code = run_step("integrate-1-check.py", ["--base-branch", base, "--wip-data-skill", args.wip_data_skill])
        if code:
            return code
        code = run_step("integrate-3-rebase.py", ["--base-branch", base, "--wip-data-skill", args.wip_data_skill])
        if code:
            return code
        print()
        confirm = input("WIP commits at the tip are already squashed (or none exist)? [y/N]: ")
        if confirm not in ("y", "Y"):
            raise Failure("Integration cancelled after the rebase; the base is untouched.")
        code = run_step("integrate-1-check.py", ["--base-branch", base, "--wip-data-skill", args.wip_data_skill])
        if code:
            return code

        print()
        print("Integration mode:")
        print(f"  1  Commits  keep every commit, fast-forward '{base}' (no merge commit)")
        print(f"  2  Squash   collapse the branch into one commit, fast-forward '{base}'")
        print("  3  Request  collapse into one commit, push the branch, open a request")
        print("  4  RebaseMerge  push the branch with its commits, open a request;")
        print("                 integrate-5-rebase-merge.py lands it once CI passes")
        modes = {"1": "Commits", "2": "Squash", "3": "Request", "4": "RebaseMerge"}
        mode = ""
        while not mode:
            mode = modes.get(input("Choose 1, 2, 3, or 4: ").strip(), "")
            if not mode:
                print("Answer 1, 2, 3, or 4.")

        message = ""
        if mode in ("Squash", "Request"):
            print("The commit message must match the commit message format; the squash is rejected otherwise.")
            message = input("Single commit subject: ")
            if not message.strip():
                raise Failure("A non-empty commit message is required.")
    except (OSError, EOFError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return run_step("integrate-4-finish.py", [
        "--mode", mode, "--message", message, "--base-branch", base,
        "--commit-message-skill", args.commit_message_skill, "--wip-data-skill", args.wip_data_skill])


if __name__ == "__main__":
    sys.exit(main())
