---
name: an-dr-convention-pull-request
description: The format of a pull or merge request when the host repository has no template of its own — a commit-style title, then Problem, Changes, Trade-offs, How to verify, and Notes, readable in under a minute, with no mention of AI. Use when opening, writing, reviewing, or editing a GitHub pull request or GitLab merge request; check-pull-request.py in this skill enforces it.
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

- Written like a commit subject: `type(scope): summary`, imperative, lowercase first word, no trailing period; `!` after the scope for a breaking change.
- At most 72 characters together with the ` (#N)` a squash merge appends, so 64 when the number is not known yet; the `type(scope)!: ` prefix within 20 characters.
- Types: `feat`, `fix`, `docs`, `refactor`, `test`, `style`, `chore`, `build`, `ci`, `perf`, `revert`.
- A squash merge lands the title as the commit subject, so it names the whole change, not the last commit.

## Body

The first three sections mean what they mean in a commit message body, but Problem and Changes are always there, since the reviewer has not seen the work; the last two exist because a request has a reviewer. Sections in this order, each a `##` heading:

| Section            | When                             | Holds                                                                                                                     |
| ------------------ | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `## Problem`       | always, first                    | What went wrong or was missing and why it matters, in plain words a newcomer understands; the linked issue (`Closes #12`) |
| `## Changes`       | always                           | One line per change, most important first, breaking changes first and marked `**Breaking:**`                              |
| `## Trade-offs`    | a reasonable option was given up | A list, one cost per line, with why it is acceptable when that is not obvious                                             |
| `## How to verify` | for reviewers                    | Commands or steps a reviewer runs, what was tested, and what was not                                                      |
| `## Notes`         | for reviewers                    | Migration, risks, deliberate omissions, follow-up work                                                                    |

- Trade-offs appear only when the rejected option was a reasonable choice; a plain win has none. They name what can no longer be done, or is now harder, slower, or riskier, and do not restate the design.
- A change says what a user or reviewer notices, not which files moved; the diff already lists files.
- No list of commits, no restating the diff, no filler ("This PR…", "I hope", "Please review").
- A visible change carries a screenshot or a short recording.
- Short wins: a small fix may be two Problem sentences and two Changes lines.
- History keeps the commit messages, not the description: How to verify and Notes are for the review only, and anything a future reader needs belongs in the commits.

## No AI

No AI tool appears anywhere in the title or body as author, co-author, assistant, or generator:

- no "generated with", "written by", "created by", or "assisted by" naming a model, agent, or assistant;
- no robot emoji marker, no `Co-Authored-By:` or similar trailer, no tool address such as `noreply@anthropic.com`.

A tool named as the subject of the work is allowed: `feat(install): link the skills into the Claude Code directory`.

## Check

`python scripts/check-pull-request.py --title '<title>' --body-path <file>` (or `--body '<text>'`, and `--number <N>` once the request exists) verifies the title against the limit with its merge suffix, the section names and order, the required sections, and the AI rule; it exits non-zero on any violation and lists each one, and warns without failing about a long prefix.

## Example

```markdown
fix(parser): accept empty input files

## Problem

Closes #41. Exporters write an empty file for each day without data, and the parser crashed on it, so one quiet day stopped the whole nightly batch.

## Changes

- Return an empty document for a zero-byte file instead of raising
- Report the file name when a later parse step fails

## How to verify

- `python -m pytest tests/test_parser.py`
- Run `parse samples/empty.txt`: it prints `0 records`.
```
