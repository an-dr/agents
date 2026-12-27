---
name: an-dr-convention-commit
description: A commit a person can review — one clear purpose, at most 1000 changed lines, and an informative, concise message in Conventional Commits narrowed to a typed subject and an optional Problem, Changes, and Trade-offs body, with no Markdown and no AI attribution. Use when planning, splitting, composing, reviewing, or rewriting commits and their messages; check-message.py in this skill enforces the message.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "3.0.0"
  an-dr.type: convention
  an-dr.dependencies: PROHIBITED
---

# Convention: commit

The main principle: a commit is human-friendly. It is written for the person who reviews it now and the one who reads it in the history later, and everything below follows from that.

## Principles

- **Reviewable by a person.** One reader can go through it in a sitting and still find its defects.
- **One clear purpose.** It solves one problem or adds one thing, and the subject can say which; two purposes are two commits.
- **Informative and concise.** The message says what the diff cannot, and nothing the diff already shows.

## Size

Size is counted in changed lines: added plus deleted, without generated files, lock files, vendored code, and recorded fixtures.

| Changed lines | Meaning                                                 |
| ------------- | ------------------------------------------------------- |
| up to 100     | right for a change complete on its own, else a fragment |
| 101 to 400    | the usual size: reviewable in one sitting               |
| 401 to 1000   | review finds fewer defects                              |
| over 1000     | too large to review                                     |

- 1000 changed lines is the maximum for a commit; a commit is split long before it when the parts stay coherent, and each part builds and passes its tests.
- A fragment is a commit that makes sense only next to another: the test, documentation, roadmap note, or correction of a change made elsewhere on the branch. It belongs in the commit it completes.
- There is no minimum size: a small commit with its own purpose, such as a fix, stays its own, and unrelated changes are never joined to reach a size.
- A fix of behaviour that users already have is a `fix` commit of its own, never a part under a `docs`, `test`, or `refactor` subject.
- One mechanical change that cannot be split, such as a rename, a formatter run, or generated code, is exempt as a commit of its own, and its message says so.
- Lines are a rough measure: a change spread over many files is harder to review than its count says.

## Message

Base: [Conventional Commits](https://www.conventionalcommits.org/en/about/); anything not narrowed here stays as the spec defines it.

## Message precedence

- The host repository's own message style wins over this message format when its history shows a clear one that differs from this format.
- Otherwise this format applies, and `check-message.py` enforces it.
- Attribution holds in both cases.

## Format

```text
type(scope)!: imperative summary

Problem:
The reason the subject does not give away.

Changes:
- area: first part
- area: second part

Trade-offs:
- what is given up, or now harder, slower, or riskier

BREAKING-CHANGE: what breaks
Closes: #31
Refs: #44, ABC-123
```

## Subject

- `type(scope)!: summary`; `!` marks a breaking change.
- Type: `feat`, `fix`, `docs`, `refactor`, `test`, `style`, `chore`, `build`, `ci`, `perf`, `revert`, nothing else. Two types means two commits.
- `DO-NOT-MERGE: summary`, without scope or `!`, marks a temporary commit that must not be integrated when the work is done.
- Scope: a short noun, one word where possible; required when the change is confined to one component, omitted when genuinely cross-cutting.
- Only scopes listed under `## Commit scopes` in the host's root `AGENTS.md`; a new scope is added to that list first, never per commit.
- Imperative mood, lowercase first word, no trailing period, at most 72 characters including type and scope: GitHub cuts a longer subject and moves the rest into the body. Request and issue numbers go into the footers.
- A `fix` subject may state the symptom when the bug is the point: `fix(webview): dragging a row selects the text under it`.

## Body

The subject alone is the default: a removed duplication or a feature whose use is plain from its name needs no body. A section appears only when it tells the reader something the subject does not, in this order, each label alone on its line, a blank line between sections:

| Section       | When                                                  | Holds                                                                                                  |
| ------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| `Problem:`    | the reason cannot be guessed from the subject         | The cause or the effect of what went wrong, in plain words a newcomer understands; jargon only defined |
| `Changes:`    | the commit has two or more parts worth naming         | Two to five `- area: what changed` entries, with a reason only when nothing above explains it          |
| `Trade-offs:` | a reasonable option was given up, or the change costs | One to five `- ` entries, one cost each, with why it is acceptable when that is not obvious            |

- A Problem that negates the subject is left out: "There was no delete button" under `feat(reviews): add a delete button`.
- Problem is prose in full sentences, one line per paragraph: viewers wrap long lines, and an unwrapped paragraph edits without reflowing.
- Trade-offs name what can no longer be done, or is now harder, slower, or riskier, and do not restate the design; when the alternative was simply worse, the change is a win and the section is omitted.
- Entries take one line each, never wrapped, near 72 characters under Changes; lowercase, no trailing period.
- An entry starts with a letter; a leading `-`, `--`, `.`, `*`, `#`, or digit and period reads as Markdown, so it is rephrased, not escaped: `cargo: take every name from --features`, not `--features took only …`.
- Labels are plain text, never `#` headings: git deletes lines starting with `#` as comments.
- Only what the commit does or was observed to do; untested behaviour is described as added: `ci: add builds for three platforms`, not `ci: built for three platforms` before CI ran.
- The format is a house rule on top of Conventional Commits, which leaves the body free; the order follows the problem, solution, trade-off order the Linux kernel and git ask of their commit messages.

## Markdown

- None: `git log` and GitHub show messages preformatted, so backticks, bold, headers, and links appear literally and spend length.
- Identifiers go bare.
- The `- ` marker under Changes and Trade-offs is the one exception.

## Footers

The last paragraph, after a blank line, one `Key: value` per line, so that git reads them as trailers. In this order, each only when it applies:

| Footer             | When                                            | Holds                                                                           |
| ------------------ | ----------------------------------------------- | ------------------------------------------------------------------------------- |
| `BREAKING-CHANGE:` | whenever the subject carries `!`                | The consequence, on one line                                                    |
| `Closes:`          | the commit finishes an issue                    | One issue; a line for each, since GitHub closes only the first of a list        |
| `Refs:`            | the commit belongs to a request or related item | One line, separated by commas: the request first, then issues, stories, commits |

- The request is the pull request, merge request, or whatever the platform calls it. Every reference is written as its platform links it: `#44` on GitHub, `!123` on GitLab, `ABC-123` in a tracker, a full link when there is no short form.
- `BREAKING-CHANGE` is the synonym Conventional Commits allows for `BREAKING CHANGE`; git reads only the hyphenated key as a trailer.
- `git log --format='%h %s  %(trailers:key=Refs,valueonly,separator=%x2C)'` shows the references next to the subjects.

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
refactor(servers): remove the duplicated config parser
```

```text
fix(ci): pass cargo features as one comma-separated value

Problem:
The win-arm64 release shipped without its command-line tool, because the shell split the feature list at its spaces.
```

```text
feat(install): ask each AI tool to report its progress

Changes:
- install: add the line to the file each tool always loads
- uninstall: take the line out again
```

```text
feat(git)!: return typed errors from remoteOperation

Problem:
Callers could not tell a wrong password from a dropped connection, so each one parsed git's error text and broke when git reworded it.

Changes:
- git: map exit codes to auth, network, and conflict errors
- sync: branch on the error type instead of reading stderr

Trade-offs:
- every caller has to change at once
- an unknown git exit code is reported as a network error

BREAKING-CHANGE: remoteOperation returns Result instead of bool
Closes: #31
Refs: #44
```
