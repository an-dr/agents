# Work by stage

- BRANCH → create the work branch from the base, named by `an-dr-convention-branch-name`, and publish it before any work. Vibe has no such stage: do the same before its first edit.
  1. Commit the state in its own `DO-NOT-MERGE:` commit and push with `--set-upstream`; platforms refuse a request for a branch without commits.
  2. Open the draft request as `an-dr-dev-integrate`'s `references/pull-request.md` describes, its text taken from the request and the plan. Unavailable → tell the user what is missing, once, and go on; try again at the next push only when that changed.
  3. Tell the user the request's link and record it in the handoff's `files`.
- DOCS → `an-dr-dev-write-documentation`, starting with any DESIGN specification draft, written as the final documents and then deleted; new project → README via `an-dr-dev-write-readme`; leave it uncommitted for the iteration's COMMIT.
- BUILD → `an-dr-dev-implement-code` for the active iteration only, with its DOCS output as the specification; a documentation gap is reported, not filled in code; a conflict between docs and code becomes a question; no commit until COMMIT.
- VERIFY → `an-dr-dev-test` for changed code, `an-dr-dev-review` in Quick mode for the iteration's changes; Supervised: the user approves the iteration, otherwise record the verdict; per iteration only the build, lint, and the tests this iteration could break; docs-only → sources, links, consistency via `an-dr-dev-write-documentation`; issues → BUILD, after `an-dr-dev-debug` when a cause is not evident.
- Branch tests → in every flow, once the last commit is pushed and before asking the user to approve the result: CI's result for that commit, as `an-dr-dev-test` describes; do not repeat it locally. Fix each failure with a fixup into the iteration that introduced it. Go on with the summary while CI runs, but `present` the result only when CI passed, or say in that reply why it could not.
- COMMIT → `an-dr-git-modify-history`, with the current progress state in its own `DO-NOT-MERGE:` commit; push the work branch, which updates the draft request. Pass the base as `-Range <base>..HEAD`, `<base>` being the `Base:` line of `status`.
- HANDOVER → after the result is approved, leave the branch and its request ready to merge by anyone, even without agents, then stop:
  1. Address the unresolved threads of the draft request, then regroup the branch once with `an-dr-git-modify-history`: fixups folded, superseded commits dropped, one commit per logical change — every work commit in its final state.
  2. Remove leftovers the flow created that are not repository content.
  3. Strip every work file and drop every `DO-NOT-MERGE:` commit: `python <an-dr-git-modify-history>/scripts/strip-tmp-files.py --base <base>` removes work files and drops work-file-only commits; drop any remaining `DO-NOT-MERGE:` commit so zero remain on the branch. The local files stay on disk, untracked — never committed or pushed after handover.
  4. `finish`: verifies the branch is clean (no `DO-NOT-MERGE:` commits, work files, reverts, or uncommitted changes), records `branch.<work>.an-dr-base` locally, and marks the local state handed over.
  5. Push the clean branch with `--force-with-lease`; nothing agent-only reaches the remote.
  6. Rewrite the request's title and description for the finished branch, as `references/pull-request.md` of `an-dr-dev-integrate` describes, and mark it ready (`gh pr ready` / `glab mr update --ready`); open it ready now when it could not be opened before.
  7. Verify merge readiness: run `python <an-dr-dev-integrate>/scripts/integrate-1-check.py --wip-data-skill <an-dr-ai-use-wip-data>` and `python <an-dr-git-modify-history>/scripts/check-commits.py --base <base>` to confirm everything is ready to be merged by anyone, even without agents.
  8. Give the user the link and say the branch and request are ready to merge by anyone, or through `an-dr-dev-integrate` when they ask.
- Base changed with `set-branch` → retarget the request. Branch dropped → close it.
