# an-dr-dev-review

Reviews a diff for defects, security issues, weakened checks, structure, convention violations, slop, and outdated patterns, records the findings in a JSON file, and renders them as an HTML report.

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

| Topic         | Question                                                   |
| ------------- | ---------------------------------------------------------- |
| Correctness   | Does it break, or open a security hole?                    |
| Completeness  | What did the change leave wrong or unprotected?            |
| Documentation | Is it still true, and enough for a newcomer?               |
| Structure     | Is each part in the right place and shape?                 |
| Conventions   | Does it follow this repository's rules and current idioms? |
| Understanding | Is what a reader needs there, and clear?                   |
| Overload      | Must a reader take in more than the task needs?            |

## How it works

```mermaid
flowchart LR
  D[Select the diff] --> M{Mode}
  M -->|Quick| J[Judge every topic in one pass]
  M -->|Multipass| P[One pass per topic]
  P --> G[Verify and merge findings]
  G --> N
  J --> L[Layout check of added files]
  J --> S[Slop check of added lines]
  J --> W[Weakening check of tests]
  J --> C[Documentation check]
  L --> N[review-note.py per finding]
  S --> N
  W --> N
  C --> N
  N --> H[JSON record rendered to HTML]
```

- Every finding has a tight location and a concrete recommendation. Taste and writing preferences are not findings, and host conventions override general ones.
- Added files are placed by the layout convention; errors in paths the diff touches are findings, errors elsewhere are noted as existing debt.
- Slop in added lines — comments restating code, options nobody uses, unchecked paths — gets its own section.
- `check-weakening.py` lists added suppressions, skipped tests, stubs, deleted tests, and lost assertions; each one the change does not justify is a finding.
- For a non-trivial decision it offers a doubt pass: a fresh-context subagent sees only the claim and the diff and tries to disprove it. It runs only if you accept.

The criteria of each topic are in its own file, `references/review-<topic>.md`. The rules for writing stay with the skill that writes; the review only says how to find where a change breaks them.

## What you get

A `code-review` JSON record (the authority) and an HTML report built from it, ranked by the dark-cockpit levels. Findings send the work back to implementation.

## Related skills

- [an-dr-dev-test](../an-dr-dev-test/README.md) — runs beside it in VERIFY.
- [an-dr-concept-dark-cockpit](../../concepts/an-dr-concept-dark-cockpit/README.md) — finding levels.
