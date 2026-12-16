# an-dr-convention-commit-message

The commit message format when the repository has no clear style of its own: Conventional Commits narrowed to a typed subject, an optional body of Problem, Changes, and Trade-offs sections, footers, no Markdown, and no AI attribution.

## When it runs

A convention is read, never run. Skills load it when composing, reviewing, or rewriting a commit message. `python scripts/check-message.py` is the single enforcement point and also works as a `commit-msg` hook.

## How it works

```text
feat(install)!: link the skills into the tool's user directory

Problem:
Installed skills went stale after every pull, because the installer copied them once and never again.

Changes:
- install: link each skill folder to the clone
- docs: tell users to re-run the installer once

BREAKING CHANGE: re-run the installer after upgrading
```

- **Subject:** a type from a fixed list, a scope from the host's `AGENTS.md` scope list, an imperative lowercase summary, at most 72 characters; `!` marks a breaking change.
- **Body:** omitted when the subject says it all. Each section appears only when it adds something: `Problem:` gives a reason that cannot be guessed, `Changes:` lists the parts when there are two or more, and `Trade-offs:` lists what the change costs.
- **No Markdown** apart from the `- ` marker under Changes and Trade-offs, because `git log` shows it literally. Labels are plain text: git drops `#` lines as comments.
- **Footers** in the last paragraph; `BREAKING CHANGE:` is required with `!`.
- **Attribution:** the person who ran the commit is its author. No AI co-author trailer, "generated with" line, or tool address — the checker rejects them.

## What you get

A history where every subject scans in one line, every commit explains itself at the length it needs, and every commit was checked by the same script, whichever tool made it.

## Related skills

- [an-dr-git-modify-history](../../actions/an-dr-git-modify-history/README.md) — records and rewrites commits with it.
