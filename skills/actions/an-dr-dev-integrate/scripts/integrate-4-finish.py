"""Complete the integration in the mode the user chose.

--mode is mandatory: the mode is a user decision and has no default.
Request and RebaseMerge push the branch and open a pull request, or reuse the open one;
integrate-5-rebase-merge.py lands a RebaseMerge request once CI passes.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

from integrate_common import (
    assert_ancestor,
    assert_clean_tree,
    assert_feature_branch,
    assert_landable,
    Failure,
    gh_available,
    git,
    git_tolerant,
    resolve_base,
    run_step,
    squash_point,
)


MODES = ("Commits", "Squash", "Request", "RebaseMerge")


def remote_branch_exists(branch: str) -> bool:
    """Report remote-branch existence and distinguish transport failures."""
    result = subprocess.run(["git", "ls-remote", "--exit-code", "--heads", "origin", f"refs/heads/{branch}"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if result.returncode == 0:
        return True
    if result.returncode == 2:
        return False
    detail = "\n".join((result.stdout + result.stderr).splitlines())
    raise Failure(f"Unable to inspect origin branch '{branch}'.\n{detail}")


def remote_web_url() -> str:
    """Convert the origin URL to a browsable https URL, or return an empty string."""
    code, url = git_tolerant("remote", "get-url", "origin")
    url = url.strip()
    if code != 0 or not url:
        return ""
    url = re.sub(r"\.git$", "", url)
    if match := re.match(r"^[^@/]+@([^:]+):(.+)$", url):
        return f"https://{match.group(1)}/{match.group(2)}"
    if match := re.match(r"^ssh://[^@/]+@(.+)$", url):
        return f"https://{match.group(1)}"
    return url


def gh(*arguments: str) -> str:
    """Run the GitHub CLI and raise with its output on any nonzero exit."""
    result = subprocess.run(["gh", *arguments], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if result.returncode:
        raise Failure(f"gh {' '.join(arguments[:2])} failed; the branch is pushed.\n{(result.stdout + result.stderr).strip()}")
    return result.stdout


def publish_request(branch: str, base: str) -> None:
    """Open the branch's pull request, or retarget the open one and mark a draft ready."""
    listed = json.loads(gh("pr", "list", "--head", branch, "--state", "open",
                           "--json", "number,isDraft,baseRefName,isCrossRepository,url"))
    # --head matches the name alone, so a fork's branch of the same name is listed too.
    request = next((item for item in listed if not item["isCrossRepository"]), None)
    if request is None:
        print(f"Opening a pull request into '{base}'...")
        print(gh("pr", "create", "--base", base, "--head", branch, "--fill"), end="")
        return
    number = str(request["number"])
    print(f"Reusing the open pull request {request['url']}")
    if request["baseRefName"] != base:
        gh("pr", "edit", number, "--base", base)
        print(f"Retargeted it from '{request['baseRefName']}' to '{base}'.")
    if request["isDraft"]:
        gh("pr", "ready", number)
        print("Marked it ready for review.")


def mode_argument(value: str) -> str:
    """Accept a mode in any case, as the PowerShell ValidateSet did."""
    for mode in MODES:
        if mode.casefold() == value.casefold():
            return mode
    raise argparse.ArgumentTypeError(f"invalid choice: {value!r} (choose from {', '.join(MODES)})")


def main() -> int:
    # Windows gives a pipe the legacy code page, which cannot carry every text printed here.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", "-Mode", required=True, type=mode_argument, help=" | ".join(MODES))
    parser.add_argument("--message", "-Message", default="", help="subject of the collapsed commit (Squash, Request)")
    parser.add_argument("--base-branch", "-BaseBranch", default="", help="base branch (default: the branch the work started from)")
    parser.add_argument("--wip-data-skill", "-WipDataSkill", required=True, help="folder of the an-dr-ai-use-wip-data skill")
    parser.add_argument("--commit-message-skill", "-CommitMessageSkill", default="", help="folder of the an-dr-convention-commit skill, required by Squash and Request")
    args = parser.parse_args()
    try:
        base = resolve_base(args.base_branch, args.wip_data_skill)
        branch = assert_feature_branch(base)
        assert_clean_tree()
        assert_landable(base, args.wip_data_skill)
        collapses = args.mode in ("Squash", "Request")
        if collapses and not args.message.strip():
            raise Failure(f"--mode {args.mode} collapses the branch into one commit, so --message is required.")
        if collapses and not args.commit_message_skill.strip():
            raise Failure(f"--mode {args.mode} checks --message through commit-message, so --commit-message-skill is required.")

        print(f"Refreshing 'origin/{base}'...")
        print(git("fetch", "origin", base), end="")
        assert_ancestor(f"origin/{base}", "HEAD")

        if collapses:
            code = run_step("integrate-2-squash.py", [
                "--hash", squash_point(base), "--message", args.message, "--base-branch", base,
                "--commit-message-skill", args.commit_message_skill, "--wip-data-skill", args.wip_data_skill])
            if code:
                return code

        if args.mode in ("Request", "RebaseMerge"):
            if remote_branch_exists(branch):
                # Refresh the tracking ref so --force-with-lease compares against reality.
                git("fetch", "origin", branch)
            print(f"Pushing '{branch}' to origin...")
            print(git("push", "--force-with-lease", "--set-upstream", "origin", branch), end="")
            if gh_available():
                publish_request(branch, base)
                print(f"\nRequest ready. '{base}' is untouched and '{branch}' still exists.")
            else:
                web = remote_web_url()
                print("\nThe branch is pushed, but no request was opened: the GitHub CLI is not installed.")
                print(f"Open it by hand from '{branch}' into '{base}'" + (f" at {web}." if web else "."))
            if args.mode == "RebaseMerge":
                print("Once CI passes and the user says merge, land it with integrate-5-rebase-merge.py.")
            else:
                print("The review platform merges it and deletes the branch.")
            return 0

        print(f"Fast-forwarding '{base}' to '{branch}'...")
        print(git("checkout", base), end="")
        print(git("merge", "--ff-only", branch), end="")
        print(f"Pushing '{base}'...")
        print(git("push", "origin", base), end="")
        assert_ancestor(branch, base)
        print(f"Deleting local feature branch '{branch}'...")
        print(git("branch", "-D", branch), end="")
        if remote_branch_exists(branch):
            print(f"Deleting remote feature branch '{branch}'...")
            print(git("push", "origin", "--delete", branch), end="")
        else:
            print(f"Remote feature branch '{branch}' does not exist; skipping deletion.")
        print()
        print(git("log", "--oneline", "-5"), end="")
        print(f"Integration complete. Feature branch '{branch}' was removed.")
    except (OSError, ValueError, Failure) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
