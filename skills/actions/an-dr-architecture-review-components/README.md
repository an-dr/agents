# an-dr-architecture-review-components

Reviews the components of a skill set, module, or package against the clean-architecture component principles: it maps every arrow, measures each component's stability and abstractness, judges cohesion, proposes the cheapest fix for each problem in an HTML analysis, and applies only the fixes you approve.

## When it runs

When a dependency graph has cycles, a component names more than it needs, a component changes for unrelated reasons, or a component should become stable.

## How it works

```mermaid
flowchart LR
  M[Map arrows and metrics] --> C[Judge each component]
  C --> J[Judge each arrow, cycles first]
  J --> R[HTML analysis, nothing changed yet]
  R --> A{You approve fixes}
  A --> F[Apply approved fixes only]
```

Each component gets Fan-in, Fan-out, instability I, abstractness A, and distance D from the main sequence, and is checked for REP, CCP, and CRP breaks, fixed by merging or splitting with the traded principle named.

Each arrow lands in one bucket:

| Bucket    | Fix                                                     |
| --------- | ------------------------------------------------------- |
| Needless  | Delete it                                               |
| Misplaced | Point to the real owner, delete the restatement         |
| Reversed  | The consumer points at the stable part, not the reverse |
| Shared    | Extract the shared part into a common component         |
| Genuine   | Keep it, declared                                       |

Fixes are chosen cheapest first: delete, return a result instead of calling back, invert behind an interface, extract, merge or split, stabilise. The report records the starting counts — arrows, cycles, heavy dependents — so the improvement can be measured.

## What you get

A `component-review-report` HTML report with one proposed fix per problem, then a smaller, acyclic graph after the approved fixes.

## What you decide

Which proposed fixes to apply.

## Related skills

- [an-dr-concept-clean-components](../../concepts/an-dr-concept-clean-components/README.md) — the cohesion and stability principles it applies.
- [an-dr-concept-clean-dependencies](../../concepts/an-dr-concept-clean-dependencies/README.md) — the rules it applies.
- [an-dr-agents-repo-build-dependencies](../../_repository/an-dr-agents-repo-build-dependencies/README.md) — the skill graph diagram.
