---
name: an-dr-dev-write-proposal
description: Produce one human-facing HTML change-proposal report before the user approves a design or change — scope, proposed architecture, affected components, options, risks, and verification plan — in diagrams and plain prose. Use whenever a design or change proposal requires user approval.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-concept-ai-slop an-dr-convention-diagram an-dr-convention-html-report an-dr-dev-write-documentation an-dr-files-build-report
  an-dr.artifact.kind: change-proposal
  an-dr.artifact.pin-latest: true
---

# Change proposal report

Defers: prose to `an-dr-dev-write-documentation`, page format and levels to `an-dr-convention-html-report`, build and publish to `an-dr-files-build-report`.

## Decide

- Generate this report only when the user must approve the proposed design or change.
- Skip it when no approval is needed.

## Gather

Read the request list, constraints, done criteria, exclusions, relevant repository code, architecture docs, ADRs, any specification draft or options analysis, and every answered or open question. Every statement about the current repository comes from observed files; proposed behavior is clearly marked as proposed.

## Write the sections

1. Summary: what is proposed and why in a few sentences, the constraints and exclusions that bound it, and what approval authorizes.
1. Scope and requests: each requested item and explicit exclusion, with what the proposal covers.
1. Proposed architecture: the layers or boundaries before and after the proposed change, as diagrams.
1. Dependency impact: every component to add, change, or leave untouched, visually distinct with a legend.
1. Affected components: per new or changed component, its responsibility, touch-points (code, docs, schemas, tests), and public interface only when the reader needs it.
1. Options and decisions: options weighed, trade-offs, steelman and pre-mortem when applicable, answered questions, and any open decision the user must settle.
1. Verification plan: what tests, checks, or manual steps will prove the done criteria once built.
1. Risks and reversibility: main failure modes, blast radius, and how the change can be reversed or mitigated.

Omit a section only when empty, and say so in the summary.

- Explain the proposed change, not the whole repository; every section states something the approver needs, free of `an-dr-concept-ai-slop` signals.
- Diagrams follow `an-dr-convention-diagram`: one level each, an overview first and its parts after; run its `check-diagrams.py` on the page before building it.
- Levels for risks and open decisions: low-risk reversible choice → `ok`; open decision or notable trade-off → `notice`; high blast radius or migration risk → `high`; blocking contradiction or unresolved requirement → `critical`.
- Code only as interface signatures or short examples; never full implementation.

## Deliver

1. Write the page at a `change-proposal` path with extension `html`.
2. Build, verify, and publish it through `an-dr-files-build-report`, again after every later edit.
3. State whether visual verification is complete or blocked; generated HTML alone is not verified.
4. Report the stamped and latest paths to the user alongside the approval request.

## Rules

- The report edits nothing in the repository.
