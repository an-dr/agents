# an-dr-convention-pull-request

The format of a GitHub pull request or GitLab merge request: a reviewer who has not seen the work knows in under a minute what changes, why, and how to check it.

## When it runs

A convention is read, never run. Skills load it when opening, writing, reviewing, or editing a request. `python scripts/check-pull-request.py` enforces it.

## How it works

```text
fix(parser): accept empty input files

Empty input files crashed the parser; they now yield an empty result.

## Changes
## Why
## How to verify
## Notes
```

- **Title:** a commit subject, so a squash merge lands a valid commit.
- **Opening:** one or two sentences on what and why, before any heading.
- **Sections:** Changes always; Why, How to verify, and Notes when they have content, in that order.
- **No AI:** no tool is named as author, co-author, assistant, or generator, anywhere.

The host repository's own request template overrides the format, never the AI rule.

## What you get

Requests a reviewer can scan top-down, and titles that merge as clean commits.

## Related skills

- [an-dr-convention-commit-message](../an-dr-convention-commit-message/README.md) — the subject format the title follows.
- [an-dr-dev-integrate](../../actions/an-dr-dev-integrate/README.md) — opens requests in this format.
