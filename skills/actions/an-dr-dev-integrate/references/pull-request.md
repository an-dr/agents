# Pull request path

The default integration for a branch on a supported platform. "Request" means a GitHub pull request, a GitLab merge request, or whatever the remote's platform calls it.

## Detect the platform

- `gh auth status` succeeds and `origin` is on GitHub → GitHub through `gh`.
- `glab auth status` succeeds and `origin` is on GitLab → GitLab through `glab`.
- Anything else (no remote, no CLI, no authentication, another platform) → name what is missing and use the local modes instead.

## Open it

- When the user asks to integrate the branch, or to open a request for it, write the title and the description to a temporary file in the format `an-dr-convention-pull-request` defines, covering the whole branch, and run its `check-pull-request.py --title '<title>' --body-path <file>` until it passes.
- Open it: `gh pr create --base <base> --title '<title>' --body-file <file>` or `glab mr create --target-branch <base> --title '<title>' --description "$(cat <file>)"`; link any change report under Notes.
- Later edits to the title or description pass the same check before `gh pr edit` or `glab mr update`.
- One request per branch; later commits are pushed to it, so platform CI runs on each.

## Address review comments

When the user says to address the comments:

1. Read every unresolved thread (`gh pr view --comments`, or `gh api` for review threads; `glab mr note list`).
2. Fix each one with a new commit; never rewrite history while the request is open, so the threads stay attached to the lines they discuss.
3. Reply to each thread with what changed, or why it was not changed, and resolve the ones that are fixed.
4. Push, then tell the user which threads were fixed, answered, or left open.

## Merge

Only on the user's explicit request to integrate:

1. Run steps 1 and 3 of the skill (check, then drop the `DO-NOT-MERGE:` tip and rebase); if the history is still a work log, regroup once as in [regroup.md](regroup.md). Push with `--force-with-lease`.
2. Wait for checks to pass on the pushed commit; a failing check goes back to the user, never merged around.
3. Merge with the repository's own merge method:
   - GitLab: `glab mr merge --remove-source-branch` applies the project's configured method.
   - GitHub has no single default: read `gh repo view --json mergeCommitAllowed,rebaseMergeAllowed,squashMergeAllowed`. Exactly one allowed → use it, unless it is squash and step 4 refuses it. Several → ask the user which of the allowed methods, leaving out squash when step 4 refuses it, as one `an-dr-ai-use-user-interface` question. Then `gh pr merge --<method> --delete-branch`.
4. A squash writes one new commit, so it must be a commit a person can review under `an-dr-convention-commit`. Before choosing or offering it, run `python <skill>/scripts/check-squash-size.py [--base-branch <name>]`; on failure, do not squash: use the repository's rebase or merge method when it allows one, otherwise tell the user the branch must be regrouped into reviewable commits first.
5. The platform's default squash message is the title plus the branch's commit messages pasted together. Never accept it:
   - Compose the message with `an-dr-git-modify-history` for the whole change: the subject is the request title with the ` (#N)` suffix, the body follows `an-dr-convention-commit`.
   - Validate it with that skill's `check-message.py --path <file>` until it passes.
   - Pass it explicitly: `gh pr merge --squash --subject '<subject> (#N)' --body-file <body> --delete-branch`, or `glab mr merge --squash --squash-commit-message "$(cat <file>)"`.
   - After the merge, fetch the base and run `check-message.py --commit <merged sha>`; report a failure, never rewrite the base to fix it.
6. Fast-forward the local base to the merged result and delete the local branch.
