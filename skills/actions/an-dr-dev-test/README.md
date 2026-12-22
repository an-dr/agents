# an-dr-dev-test

Verifies a code change: picks the relevant tests, covers boundaries and failures, adds regression tests for bugs, and reports honestly what testing did and did not establish.

## When it runs

For every change to executable code.

## How it works

```mermaid
flowchart TD
  C[Changed behaviour] --> K{Kind of change}
  K -- docs or comments only --> D[No suite; claims and links checked]
  K -- code --> A[Affected tests: changed units, callers, dependents]
  A --> B[Happy path, boundaries, failures, no-op safety]
  B --> F{Bug fix?}
  F -- yes --> R[Reproducing test first, kept as regression anchor]
  X[Your explicit request] --> S[Full suite]
  Y[Release or shared build or deps change] --> O[Full run advised and offered]
```

- Local runs cover only the affected tests; the full suite runs locally only when you ask for it. Before a release or after a shared build or dependency change, the agent advises a full run and asks. A check of a whole branch covers everything it touched, and the report says which tests ran locally and which are left to CI.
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
