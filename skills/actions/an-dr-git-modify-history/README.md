# an-dr-git-modify-history

Every commit the agent makes goes through this skill, so history reads as a list of coherent, well-described changes rather than a log of attempts.

## When it runs

- Whenever work is ready to commit.
- Before any push or integration, to regroup commits not yet delivered.
- When existing messages on an unpushed branch break the commit format.

## How it works

```mermaid
flowchart LR
  W[Work ready] --> G[Regroup undelivered commits]
  G --> D[Draft message]
  D --> K{Format check}
  K -- fails --> D
  K -- passes --> O{Progress up to date?}
  O -- no --> U[Report the real state]
  U --> O
  O -- yes --> C[Commit]
  C --> B{On a work branch?}
  B -- yes --> P[Push to its remote branch]
  B -- no --> S[Stay local until you ask]
```

- **Regroup first.** Fixes fold into the commit they fix, add-then-remove pairs disappear, fragments join the commit they complete, and unrelated concerns stay apart. `check-commits.py` lists each commit's size and what needs a look. Regrouped commits are built and tested one by one, because a moved commit can break the ones between while the result stays the same.
- **Checked messages.** A repository with its own message style keeps it; otherwise a script assembles the Conventional Commits message and commits only when the format checker passes.
- **No commit on outdated progress.** While work is reported through [Transparent Agent](https://github.com/an-dr/transparent-agent), the agent's commit is refused when the last report is more than 15 minutes old, so what you follow keeps up with the history. Work that waits for you or is finished never blocks, and neither do the commits you make yourself.
- **Work branches are pushed automatically.** A flow's work branch is pushed after every commit, which backs up the work and lets another machine continue it. They stay rewritable, pushed with `--force-with-lease`, except while their request is under review. The base branch is never pushed from here.
- **No work files in handed-over commits.** A handover strips every `tmp-` file and everything in `.transparent-agent/` from the work commits and keeps the files on disk.
- **References.** One command puts the pull or merge request into the `Refs:` footer of every commit on the branch.
- **Safe rewrites.** Rewriting messages validates every replacement first, keeps a backup ref, preserves authors and dates, and aborts if the resulting tree differs.

## What you get

Commits with a typed subject, and a body only where it adds something, grouped so each can be understood and reverted on its own.

## What you decide

Nothing routinely. You decide when the base branch is pushed.

## Related skills

- [an-dr-dev-integrate](../an-dr-dev-integrate/README.md) — landing the branch.
- [an-dr-dev-follow-workflow](../an-dr-dev-follow-workflow/README.md) — the COMMIT phase.
