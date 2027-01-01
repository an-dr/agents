# an-dr-dev-write-proposal

Produces one HTML change-proposal report before the user approves a design or change — scope, proposed architecture, affected components, options, risks, and verification plan — in diagrams and plain prose, so you can review and approve a proposal without piecing it together from chat messages.

## When it runs

- Whenever a design or change proposal requires your approval (including `DESIGN` in Spec and Supervised flows).
- Never when no user approval is needed.

## How it works

The report separates observed repository facts from proposed behavior, and builds a self-contained HTML page with offline-rendered diagrams.

| Section                 | Shows                                                             |
| ----------------------- | ----------------------------------------------------------------- |
| Summary                 | what is proposed and why, constraints, exclusions, what is gated  |
| Scope and requests      | each requested item and explicit exclusion                        |
| Proposed architecture   | layers and boundaries before and after, as diagrams               |
| Dependency impact       | components to add, change, or leave untouched, with a legend      |
| Affected components     | responsibility and touch-points across code, docs, schemas, tests |
| Options and decisions   | options weighed, trade-offs, answered and open questions          |
| Verification plan       | tests and checks that will prove the done criteria                |
| Risks and reversibility | main failure modes, blast radius, and rollback path               |

## What you get

A `change-proposal` HTML page under `.tmp-ai-gen/change-proposal/` (and `.tmp-ai-gen/change-proposal-latest.html`), with the path reported beside the approval request.

## Related skills

- [an-dr-dev-follow-workflow](../an-dr-dev-follow-workflow/README.md) — requires it before the design approval in Spec and Supervised.
- [an-dr-dev-design](../an-dr-dev-design/README.md) — structures deeper decisions with options, steelman, and pre-mortem.
- [an-dr-dev-analyze-changes](../an-dr-dev-analyze-changes/README.md) — the matching report after a change is built.
- [an-dr-files-build-report](../an-dr-files-build-report/README.md) — builds and verifies the page.
