# an-dr-dev-explain-changes

Writes one HTML learning guide to a change you will build on — an upstream bump, a merged branch, a dependency update — so you understand what is different now, why, and what you can do with it.

## When it runs

- When you ask what changed in something and what it means for you.
- After a dependency or submodule bump, or a merge of work you did not write, if you accept the one-line offer.

## How it works

The guide is built from the change's commits, ADRs, docs, and source, and from how your repository uses the changed parts.

| Part             | Shows                                                                  |
| ---------------- | ---------------------------------------------------------------------- |
| Lead             | the subject, range, ADRs, and the one theme of the change              |
| Mental model     | the few rules that explain the later choices                           |
| Chapters         | per concept: before and now, how, why, what it enables, lesson, limits |
| What to remember | each principle and where it appeared, and the practical shift for you  |

## What you get

A `change-guide` HTML page with a sticky chapter list, with the path or link in the reply.

## Related skills

- [an-dr-dev-analyze-changes](../an-dr-dev-analyze-changes/README.md) — the reviewer's report of a delivered change.
- [an-dr-files-build-report](../an-dr-files-build-report/README.md) — builds and verifies the page.
