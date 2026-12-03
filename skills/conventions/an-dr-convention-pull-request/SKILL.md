---
name: an-dr-convention-pull-request
description: The format of a pull or merge request when the host repository has no template of its own — a commit-style title, a one-paragraph opening, then Changes, Why, How to verify, and Notes, readable in under a minute, with no mention of AI. Use when opening, writing, reviewing, or editing a GitHub pull request or GitLab merge request; check-pull-request.py in this skill enforces it.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: convention
  an-dr.dependencies: PROHIBITED
---

# Convention: pull request

A request is read by a reviewer who has not seen the work: in under a minute they know what changes, why, and how to check it. The host repository's request template, or a clear style in its recent requests, overrides this format; the AI rule holds in every case.

## Title

- Written like a commit subject: `type(scope): summary`, imperative, lowercase first word, no trailing period, at most 72 characters; `!` after the scope for a breaking change.
- Types: `feat`, `fix`, `docs`, `refactor`, `test`, `style`, `chore`, `build`, `ci`, `perf`, `revert`.
- A squash merge lands the title as the commit subject, so it names the whole change, not the last commit.

## Body

Sections in this order, each only when it has content, except the opening and Changes:

| Part               | Holds                                                                                                   |
| ------------------ | ------------------------------------------------------------------------------------------------------- |
| Opening            | One or two sentences, no heading: what changes and why, in the reader's terms                           |
| `## Changes`       | One line per change, most important first, breaking changes first and marked `**Breaking:**`            |
| `## Why`           | The problem, the linked issue (`Closes #12`), a rejected alternative when a reviewer would ask about it |
| `## How to verify` | Commands or steps a reviewer runs, what was tested, and what was not                                    |
| `## Notes`         | Migration, risks, deliberate omissions, follow-up work                                                  |

- A change says what a user or reviewer notices, not which files moved; the diff already lists files.
- No list of commits, no restating the diff, no filler ("This PR…", "I hope", "Please review").
- A visible change carries a screenshot or a short recording.
- Short wins: a small fix may be the opening and two Changes lines.

## No AI

No AI tool appears anywhere in the title or body as author, co-author, assistant, or generator:

- no "generated with", "written by", "created by", or "assisted by" naming a model, agent, or assistant;
- no robot emoji marker, no `Co-Authored-By:` or similar trailer, no tool address such as `noreply@anthropic.com`.

A tool named as the subject of the work is allowed: `feat(install): link the skills into the Claude Code directory`.

## Check

`python scripts/check-pull-request.py --title '<title>' --body-path <file>` (or `--body '<text>'`) verifies the title, the section order, and the AI rule; it exits non-zero on any violation and lists each one.

## Example

```markdown
fix(parser): accept empty input files

Empty input files crashed the parser; they now yield an empty result, so batch runs no longer stop on the first blank file.

## Changes

- Return an empty document for a zero-byte file instead of raising
- Report the file name when a later parse step fails

## Why

Closes #41. Exporters write empty files for days without data, and one such file aborted the whole nightly batch.

## How to verify

- `python -m pytest tests/test_parser.py`
- Run `parse samples/empty.txt`: it prints `0 records`.
```
