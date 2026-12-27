# Pull request path

The default integration for a branch on a supported platform. "Request" means a GitHub pull request, a GitLab merge request, or whatever the remote's platform calls it.

## Detect the platform

- `gh auth status` succeeds and `origin` is on GitHub → GitHub through `gh`.
- `glab auth status` succeeds and `origin` is on GitLab → GitLab through `glab`.
- Another platform with an authenticated CLI, such as Gitea or Forgejo → that CLI's equivalent of each command below; a platform without a draft state marks one with the title prefix it recognizes, such as `WIP:`, added after the title check.
- Anything else (no remote, no CLI, no authentication) → name what is missing. When integrating, use the local modes instead; when publishing a draft, go on without it.

## Open it

- One request per branch: look for an open one first (`gh pr list --head <branch>`, `glab mr list --source-branch <branch>`) and reuse it.
- Open it as a draft when publishing a branch in progress, and ready when the user asks for a review or integration. Write the title and the description to a temporary file in the format `an-dr-convention-pull-request` defines, covering the whole branch — for a draft, the problem and the planned changes — and run its `check-pull-request.py --title '<title>' --body-path <file>` until it passes.
- Open it: `gh pr create --base <base> --title '<title>' --body-file <file>` or `glab mr create --target-branch <base> --title '<title>' --description "$(cat <file>)" --yes`, each with `--draft` for a draft; link any change report under Notes.
- A branch needs at least one commit beyond the base before a request can exist.
- Later edits to the title or description pass the same check before `gh pr edit` or `glab mr update`.
- Later commits are pushed to it, so platform CI runs on each.
- A draft's history may be regrouped, but only after its unresolved threads are addressed: a regroup detaches them from their lines.
- Base changed → `gh pr edit --base <base>` or `glab mr update --target-branch <base>`. Branch dropped → `gh pr close` or `glab mr close`.

## Mark it ready

Run at handover once the branch is clean (zero `DO-NOT-MERGE:` commits, work files stripped), or when the user asks for a review or for integration.

1. Update the title and description to the finished branch.
2. `gh pr ready` or `glab mr update --ready`.

## Address review comments

When the user says to address the comments:

1. Read every unresolved thread (`gh pr view --comments`, or `gh api` for review threads; `glab mr note list`).
2. Fix each one with a new commit; never rewrite the work commits once the request is ready, so the threads stay attached to the lines they discuss. On an in-progress draft that still carries a `DO-NOT-MERGE:` checkpoint tip, keep that tip last: from a clean tree note its hash, `git reset --keep HEAD^`, commit the fixes, `git cherry-pick <hash>`, and push with `--force-with-lease`.
3. Reply to each thread with what changed, or why it was not changed, and resolve the ones that are fixed.
4. Push, then tell the user which threads were fixed, answered, or left open.

## Merge

Only on the user's explicit request to integrate:

1. Run steps 1 and 3 of the skill (verify handover finished and branch is clean, then fetch and rebase); if the history is still a work log, regroup once as in [regroup.md](regroup.md).
2. Settle the merge method, which is the repository's own:
   - GitLab: the project's `merge_method` (`glab api projects/:id`), where `ff` adds no merge commit.
   - GitHub has no single default: read `gh repo view --json mergeCommitAllowed,rebaseMergeAllowed,squashMergeAllowed`. Exactly one allowed → use it, unless it is squash and step 3 refuses it. Several → ask the user which of the allowed methods, leaving out squash when step 3 refuses it, as one `an-dr-ai-use-user-interface` question.
3. A squash writes one new commit, so it must be a commit a person can review under `an-dr-convention-commit`. Before choosing or offering it, run `python <skill>/scripts/check-squash-size.py [--base-branch <name>]`; on failure, do not squash: use the repository's rebase or merge method when it allows one, otherwise tell the user the branch must be regrouped into reviewable commits first.
4. The commits land without a merge commit (GitHub's rebase, GitLab's `ff` without a squash) → nothing else in the history names the request, so put it into each: `python <an-dr-git-modify-history>/scripts/add-reference.py --reference '<#N or !N>' --range <base> --commit-message-skill <an-dr-convention-commit>`.
5. Push with `--force-with-lease` if history changed, and mark a request that is still a draft ready. Wait for checks to pass on the pushed commit; a failing check goes back to the user, never merged around.
6. Merge: `glab mr merge --remove-source-branch`, or `gh pr merge --<method> --delete-branch`.
7. For a squash, the platform's default message is the title plus the branch's commit messages pasted together. Never accept it:
   - Compose the message with `an-dr-git-modify-history` for the whole change: the subject is the request title without a number, the body follows `an-dr-convention-commit`, and `Refs:` leads with the request.
   - Validate it with that skill's `check-message.py --path <file>` until it passes.
   - Pass it explicitly: `gh pr merge --squash --subject '<subject>' --body-file <body> --delete-branch`, or `glab mr merge --squash --squash-commit-message "$(cat <file>)" --remove-source-branch`.
   - After the merge, fetch the base and run `check-message.py --commit <merged sha>`; report a failure, never rewrite the base to fix it.
8. Fast-forward the local base to the merged result and delete the local branch.
