# an-dr-convention-commit

A commit a person can review: one clear purpose, at most 1000 changed lines, and an informative, concise message. The message format applies when the repository has no clear style of its own: Conventional Commits narrowed to a typed subject, an optional body of Problem, Changes, and Trade-offs sections, footers, no Markdown, and no AI attribution.

## When it runs

A convention is read, never run. Skills load it when planning, splitting, composing, reviewing, or rewriting commits. `python scripts/check-message.py` is the single enforcement point and also works as a `commit-msg` hook.

## How it works

- **Reviewable by a person.** A commit has one clear purpose and at most 1000 changed lines, added plus deleted, without generated, lock, vendored, and fixture files. The usual size is 100 to 400 lines. One mechanical change that cannot be split, such as a rename, is exempt.
- **No fragments, no minimum.** A test, a documentation page, or a correction that only makes sense with another commit belongs in that commit. A small change with its own purpose, such as a fix, stays separate, because it can be understood, reverted, and found by `git bisect` on its own.
- **Why these sizes.** [Google Engineering Practices, "Small CLs"](https://google.github.io/eng-practices/review/developer/small-cls.html): "100 lines is usually a reasonable size for a CL, and 1000 lines is usually too large". [SmartBear, "Best Practices for Code Review"](https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/), from its study of a Cisco team (a vendor study): review "no more than 200 to 400 lines of code (LOC) at a time", since "beyond 400 LOC, the ability to find defects diminishes".
- **Informative and concise.** The message says what the diff cannot:

```text
feat(install)!: link the skills into the tool's user directory

Problem:
Installed skills went stale after every pull, because the installer copied them once and never again.

Changes:
- install: link each skill folder to the clone
- docs: tell users to re-run the installer once

BREAKING-CHANGE: re-run the installer after upgrading
Refs: #44
```

- **Subject:** a type from a fixed list, a scope from the host's `AGENTS.md` scope list, an imperative lowercase summary, at most 72 characters; `!` marks a breaking change.
- **Body:** omitted when the subject says it all. Each section appears only when it adds something: `Problem:` gives a reason that cannot be guessed, `Changes:` lists the parts when there are two or more, and `Trade-offs:` lists what the change costs.
- **No Markdown** apart from the `- ` marker under Changes and Trade-offs, because `git log` shows it literally. Labels are plain text: git drops `#` lines as comments.
- **Footers** in the last paragraph, as git trailers: `BREAKING-CHANGE:` is required with `!`, `Closes:` names an issue the commit finishes, and `Refs:` names the pull or merge request first, then anything related. Numbers stay out of the subject, which has little room for them.
- **Attribution:** the person who ran the commit is its author. No AI co-author trailer, "generated with" line, or tool address — the checker rejects them.

## What you get

A history a person can review commit by commit, where every subject scans in one line, every commit explains itself at the length it needs, and every commit was checked by the same script, whichever tool made it.

## Related skills

- [an-dr-git-modify-history](../../actions/an-dr-git-modify-history/README.md) — records, regroups, and rewrites commits with it.
- [an-dr-dev-review](../../actions/an-dr-dev-review/README.md) — reports a commit over its size.
