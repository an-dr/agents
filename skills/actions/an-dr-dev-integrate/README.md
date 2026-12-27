# an-dr-dev-integrate

Lands a branch on its base when you ask for it, normally through its pull or merge request, and locally only when no platform is available. The base is the branch the handed-over state names, so work started on `dev` lands on `dev` from any machine; without it, the default branch.

## When it runs

- When you say to address the request's review comments.
- When you ask to integrate, merge, or land a branch; nothing lands otherwise.
- When a new work branch is published, to open its draft request; it stays a draft until you ask for a review or integration.

## How it works

```mermaid
flowchart TD
  P[You ask to integrate] --> D{Platform CLI, remote, and auth available?}
  D -- yes --> R[Open request reused, or a new one]
  R --> C{Your review}
  C -- comments --> R
  C -- approve --> M[Rebase, wait for checks, merge with the repository's method]
  D -- no --> Q[Say what is missing; ask Commits, Regroup, or Squash]
  Q --> LL[Rebase and fast-forward locally]
```

- **Review in the request.** Your comments sit on the lines they discuss. The agent answers each thread and resolves the ones it fixed. Once the request is ready it only adds work commits, so your threads never go stale; a draft's history may still be regrouped.
- **Merge method.** The request merges the way the repository is configured. GitLab applies its project setting. GitHub has no single default, so if several methods are allowed, the agent asks which one.
- **The request stays findable.** When the commits land without a merge commit, each one gets the pull or merge request in its `Refs:` footer first, such as `Refs: #44`.
- **No oversized squash.** A squash lands the whole branch as one commit, so it is refused, on a pull request and locally, when that commit would exceed the 1000 changed lines a person can review under `an-dr-convention-commit`.
- **Local fallback.** Without a platform, the agent rebases and asks you each time whether to keep every commit, regroup them into a few, or squash into one. It never adds a merge commit locally.
- **Any branch, no work files.** The `DO-NOT-MERGE:` commits at the tip are dropped and no other commit changes. A branch with a revert, a `DO-NOT-MERGE:` commit below work, or a work file in a commit that lands is refused.

## What you get

- One pull or merge request per branch, with CI on every push and a description that links the change report: a draft from the moment the work branch is published, or opened when you ask.
- After the merge: the base fast-forwarded locally, the work branch deleted locally and on the remote.

## What you decide

- Whether to integrate at all: nothing lands until you ask; a green CI run or an accepted review is not permission.
- The merge method, only when GitHub allows several.
- The local mode, only on the fallback path.

## Related skills

- [an-dr-git-modify-history](../an-dr-git-modify-history/README.md) — regrouping and commit messages.
- [an-dr-convention-pull-request](../../conventions/an-dr-convention-pull-request/README.md) — the format of the requests it opens.
