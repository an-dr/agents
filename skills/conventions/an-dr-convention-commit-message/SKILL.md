---
name: an-dr-convention-commit-message
description: The commit message format when the host repository has no clear style of its own — Conventional Commits narrowed to a typed subject, a body of Problem, Changes, and Trade-off sections, footers, no Markdown, and no AI attribution. Use when composing, reviewing, or rewriting any commit message; check-message.py in this skill enforces it.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "2.0.0"
  an-dr.type: convention
  an-dr.dependencies: PROHIBITED
---

# Convention: commit message

Base: [Conventional Commits](https://www.conventionalcommits.org/en/about/); anything not narrowed here stays as the spec defines it.

## Precedence

- The host repository's own message style wins when its history shows a clear one that differs from this format.
- Otherwise this format applies, and `check-message.py` enforces it.
- Attribution holds in both cases.

## Format

```text
type(scope)!: imperative summary

Problem:
What went wrong or was missing, and why it matters.

Changes:
- area: first part
- area: second part

Trade-off:
What was given up or rejected, and why that is acceptable.

BREAKING CHANGE: what breaks
```

## Subject

- `type(scope)!: summary`; `!` marks a breaking change.
- Type: `feat`, `fix`, `docs`, `refactor`, `test`, `style`, `chore`, `build`, `ci`, `perf`, `revert`, nothing else. Two types means two commits.
- `DO-NOT-MERGE: summary`, without scope or `!`, marks a commit that never lands, such as the workflow state; integration drops these commits at the branch tip.
- Scope required when the change is confined to one component, omitted when genuinely cross-cutting.
- Only scopes listed under `## Commit scopes` in the host's root `AGENTS.md`; a new scope is added to that list first, never per commit.
- Imperative mood, lowercase first word, no trailing period, at most 72 characters including type, scope, and the ` (#N)` a squash merge appends: GitHub cuts a longer subject and moves the rest into the body.
- The `type(scope)!: ` prefix stays within 20 characters so the summary keeps most of the line; a longer one takes a shorter scope, or none when the change is cross-cutting.
- A `fix` subject may state the symptom when the bug is the point: `fix(webview): dragging a row selects the text under it`.

## Body

The subject says what changed and the diff shows how, so the body records the why, which nothing else keeps. Omit it when the subject says everything, as for a typo or a version bump. Otherwise it holds these sections in this order, each label alone on its line, a blank line between sections:

| Section      | When                             | Holds                                                                                                              |
| ------------ | -------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `Problem:`   | every body                       | What went wrong or was missing and why it matters, in plain words a newcomer understands; jargon only when defined |
| `Changes:`   | the commit has two or more parts | Two to five `- area: what changed` entries, with a reason only when Problem does not explain it                    |
| `Trade-off:` | a reasonable option was given up | The cost first, concretely, then one reason it is acceptable                                                       |

- Problem and Trade-off are prose in full sentences, one line per paragraph: viewers wrap long lines, and an unwrapped paragraph edits without reflowing. A further paragraph continues the section above it.
- Trade-off only when the rejected option was a reasonable choice that a sensible reviewer might have preferred; when the alternative was simply worse, the change is a win and the section is omitted.
- Trade-off names the cost first: what can no longer be done, or is now harder, slower, or riskier. It does not restate the design; Problem and Changes already carry it.
- Changes entries take one line each, never wrapped, near 72 characters; lowercase, no trailing period.
- An entry starts with a letter; a leading `-`, `--`, `.`, `*`, `#`, or digit and period reads as Markdown, so it is rephrased, not escaped: `cargo: take every name from --features`, not `--features took only …`.
- Labels are plain text, never `#` headings: git deletes lines starting with `#` as comments.
- Only what the commit does or was observed to do; untested behaviour is described as added: `ci: add builds for three platforms`, not `ci: built for three platforms` before CI ran.
- The format is a house rule on top of Conventional Commits, which leaves the body free; the content follows the problem, solution, trade-off order the Linux kernel and git ask of their commit messages.

## Markdown

- None: `git log` and GitHub show messages preformatted, so backticks, bold, headers, and links appear literally and spend length.
- Identifiers go bare.
- The `- ` marker under Changes is the one exception.

## Footers

- The last paragraph, after a blank line, as git trailers are found.
- `BREAKING CHANGE: <consequence>` whenever the subject carries `!`.

## Attribution

The person who ran the commit is its author; a trailer records accountability, and the tooling is no more a co-author than the editor or compiler. No AI tool is named as author, co-author, assistant, or generator anywhere in the message:

- no `Co-Authored-By:`, `Co-Developed-By:`, `Assisted-By:`, `Authored-By:`, `Generated-By:`, or `Created-By:` trailer, whoever it credits;
- no "generated with", "written by", or "created by" line naming a model, agent, or assistant, and no robot emoji marker;
- no tool address such as `noreply@anthropic.com`.

The checker rejects these on every line, whether from `-Footer`, the body, or `-Amend`. A tool as the subject of the work is allowed: `feat(install): link the skills into the Claude Code directory`.

## Check

`python scripts/check-message.py` verifies a message file, a string (`--message`), or a commit (`--commit`) against these rules, including the scope list, and works as a `commit-msg` hook; it is the only enforcement point for every tool that records, rewrites, or validates a message. It exits non-zero on any violation and prints entry-length warnings without failing.

## Examples

```text
fix(ci): comma-separate cargo install --features on win-arm64

Problem:
The win-arm64 release shipped without its command-line tool. Cargo read only the first name in --features, because the shell split the list at its spaces.

Changes:
- ci: pass the features as one comma-separated value
- release: fail when the archive lacks the command-line tool
```

```text
fix(webview): raise the minimum window width to 1200
```

```text
feat(git)!: return typed errors from remoteOperation

Problem:
Callers could not tell a wrong password from a dropped connection, because remoteOperation returned only true or false. Each caller parsed git's error text instead, and broke whenever git reworded it.

Changes:
- git: return Result<(), RemoteError> instead of a boolean
- git: map exit codes to auth, network, and conflict variants
- sync: branch on the variant instead of parsing stderr

Trade-off:
Every caller changes at once. A boolean wrapper was rejected because it would keep the parsing alive.

BREAKING CHANGE: remoteOperation returns Result instead of bool
```

```text
refactor: store the version marker through the shared persistence module

Problem:
A crash while writing the version marker left it empty, so the next start reinstalled everything. The marker had its own writer, without the atomic write the shared module uses.
```
