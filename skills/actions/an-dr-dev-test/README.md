# an-dr-dev-test

Verifies a code change: picks the relevant tests, covers boundaries and failures, adds regression tests for bugs, and reports honestly what testing did and did not establish.

## When it runs

For every change to executable code.

## How it works

```mermaid
flowchart TD
  C[Changed behaviour] --> K{Kind of change}
  K -- docs or comments only --> D[No suite; claims and links checked]
  K -- code --> A[Tests the change could break]
  A --> B[Happy path, boundaries, failures, no-op safety]
  B --> F{Bug fix?}
  F -- yes --> R[Reproducing test first, kept as regression anchor]
  W[Whole branch, release, or shared change] --> S[Full suite on CI]
  S -- no CI --> O[Full local run offered]
```

- Local runs cover only what the last change could break, so the work is not held up by long tests: quick tests while building, then the tests of the changed units, and those of their callers only when something they use changed. The full suite runs on CI, whose result the agent reads for a whole branch.
- A longer local run needs a stated reason: you ask for it, CI does not cover the change, it can lose data or affects security, or a CI failure must be reproduced. Without CI, the agent offers the full local run. The report says which tests ran locally and which are left to CI.
- The local run is checked against the CI configuration: same commands, flags, versions, and checks, narrowed to the affected tests. What cannot be reproduced locally is named as left to CI, and a divergence between local setup and CI is reported.
- Critical behaviours are always tested: data loss, security, formats others rely on, timing, and failures. Coverage shows what no test runs; it is not a score to reach.
- Assertions are never weakened, failing tests never skipped, and an unrelated green suite is never treated as evidence.

## What you get

How closely the local run matched CI. Failures and gaps first, each with its level, then passing suites as one count line, then the next check or fix. Then the command you can run to see the change.

## What you decide

Whether the result is good enough; the agent reports, it does not decide for you.

## Related skills

- [an-dr-dev-review](../an-dr-dev-review/README.md) — reviews the same diff.
- [an-dr-dev-debug](../an-dr-dev-debug/README.md) — when a failure's cause is unclear.
