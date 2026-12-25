# Work by stage

- BRANCH → create the work branch from the base, named by `an-dr-convention-branch-name`, and publish it before any work. Vibe has no such stage: do the same before its first edit.
  1. Commit the state in its own `DO-NOT-MERGE:` commit and push with `--set-upstream`; platforms refuse a request for a branch without commits.
  2. Open the draft request as `an-dr-dev-integrate`'s `references/pull-request.md` describes, its text taken from the request and the plan. Unavailable → tell the user what is missing, once, and go on; try again at the next push only when that changed.
  3. Tell the user the request's link and record it in the handoff's `files`.
- DOCS → `an-dr-dev-write-documentation`, starting with any DESIGN specification draft, written as the final documents and then deleted; new project → README via `an-dr-dev-write-readme`; leave it uncommitted for the iteration's COMMIT.
- BUILD → `an-dr-dev-implement-code` for the active iteration only, with its DOCS output as the specification; a documentation gap is reported, not filled in code; a conflict between docs and code becomes a question; no commit until COMMIT.
- VERIFY → `an-dr-dev-test` for changed code, `an-dr-dev-review` in Quick mode for the iteration's changes; Supervised: the user approves the iteration, otherwise record the verdict; per iteration only fast checks (build, lint, tests of what it touched); docs-only → sources, links, consistency via `an-dr-dev-write-documentation`; issues → BUILD, after `an-dr-dev-debug` when a cause is not evident.
- Branch tests → after the last iteration's commit, before `SUMMARY`: tests of everything the branch touched, scoped by `an-dr-dev-test`; fix each failure with a fixup into the iteration that introduced it.
- COMMIT → `an-dr-git-modify-history`, with the current progress state in its own `DO-NOT-MERGE:` commit; push the work branch, which updates the draft request. Pass the base as `-Range <base>..HEAD`, `<base>` being the `Base:` line of `status`.
- HANDOVER → after the result is approved, leave a branch ready to integrate, then stop:
  1. Address the unresolved threads of the draft request, then regroup the branch once with `an-dr-git-modify-history`: fixups folded, superseded commits dropped, one commit per logical change.
  2. Remove leftovers the flow created that are not repository content.
  3. Strip every work file from the work commits: `python <an-dr-git-modify-history>/scripts/strip-tmp-files.py --base <base>`; the files stay on disk, untracked.
  4. `finish`: it marks the state handed over.
  5. Commit `.transparent-agent/progress.an-dr-agents.json` alone through `an-dr-git-modify-history` as `DO-NOT-MERGE: hand over <branch>`.
  6. Push with `--force-with-lease`.
  7. Rewrite the request's title and description for the finished branch, as `references/pull-request.md` of `an-dr-dev-integrate` describes, and leave it a draft; open it now when it could not be opened before.
  8. Give the user the link and say the branch is ready to integrate when they ask.
- Base changed with `set-branch` → retarget the request. Branch dropped → close it.
