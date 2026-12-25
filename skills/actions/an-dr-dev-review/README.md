# an-dr-dev-review

Reviews a diff for defects, security issues, missing or weakened tests, structure, convention violations, slop, outdated patterns, and a branch's commit history, records the findings in a JSON file, and renders them as an HTML report.

## When it runs

| Situation       | Diff reviewed                               |
| --------------- | ------------------------------------------- |
| A change        | the uncommitted changes, or the last commit |
| A whole branch  | the branch against its base                 |
| On your request | the range or codebase you name              |

## Quick or Multipass

When you ask for a review without naming a mode, it offers two:

- **Quick** — one pass over every topic. Suits a small or low-risk change.
- **Multipass (experimental)** — one separate reviewer per topic, each with a fresh context, whose findings are then checked against the code and merged. Suits a whole branch or a risky change; it costs several times the tokens.

| Topic         | Question                                                            |
| ------------- | ------------------------------------------------------------------- |
| Correctness   | Does it break anything, here or elsewhere, or open a security hole? |
| Testing       | Would a test notice if it broke?                                    |
| Documentation | Is it still true, and enough for a newcomer?                        |
| Structure     | Is each part in the right place and shape?                          |
| Conventions   | Does it follow this repository's rules and current idioms?          |
| Understanding | Is what a reader needs there, and clear?                            |
| Overload      | Must a reader take in more than the task needs?                     |
| History       | Is each commit one complete step? A whole branch only.              |

## How it works

```mermaid
flowchart TD
  D[Select the diff] --> C[Run the checks]
  C --> M{Mode}
  M -->|Quick| J[One pass, every topic]
  M -->|Multipass| P[One pass per topic]
  P --> G[Verify and merge]
  J --> N[Record and report]
  G --> N
```

- Every finding has a tight location and a concrete recommendation. Taste and writing preferences are not findings, and host conventions override general ones.
- Added files are placed by the layout convention; errors in paths the diff touches are findings, errors elsewhere are noted as existing debt.
- Slop in added lines — comments restating code, options nobody uses, unchecked paths — gets its own section.
- `check-weakening.py` lists added suppressions, skipped tests, stubs, deleted tests, and lost assertions; each one the change does not justify is a finding.
- On a whole branch, `check-commits.py` lists each commit's size, reverts, and work files, and the review proposes which commits to join or split. It changes no history, and builds each commit only when you ask.
- For a non-trivial decision it offers a doubt pass: a fresh-context subagent sees only the claim and the diff and tries to disprove it. It runs only if you accept.

The criteria of each topic are in its own file, `references/review-<topic>.md`. The rules for writing stay with the skill that writes; the review only says how to find where a change breaks them.

## What you get

A `code-review` JSON record (the authority) and an HTML report built from it, ranked by the dark-cockpit levels. Findings send the work back to implementation.

## Related skills

- [an-dr-dev-test](../an-dr-dev-test/README.md) — runs beside it in VERIFY.
- [an-dr-concept-dark-cockpit](../../concepts/an-dr-concept-dark-cockpit/README.md) — finding levels.
