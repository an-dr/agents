---
name: an-dr-dev-analyze-changes
description: Produce one human-facing HTML report of a finished change — what and why, new and upgraded components, dependency graphs, decisions, verification — in diagrams and plain prose. Use after a big change, or when the user accepts the offer after a smaller one.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.4.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-concept-ai-slop an-dr-convention-diagram an-dr-files-build-report an-dr-convention-html-report an-dr-dev-write-documentation
  an-dr.artifact.kind: change-report
  an-dr.artifact.pin-latest: true
---

# Change report

Defers: prose to `an-dr-dev-write-documentation`, page format and levels to `an-dr-convention-html-report`, build and publish to `an-dr-files-build-report`.

## Decide

- A delivery that adds a component (crate, package, module, service), adds an ADR, or changes the architecture → write it.
- Any other code delivery → offer it in one line; write only when the user accepts.

## Gather

Read the delivered diff, commits, intake requests or brief, touched ADRs and architecture docs, and the verification actually run. Every statement comes from that evidence; anything not observed goes under not verified.

## Write the sections

1. Summary: what changed and why in a few sentences, the rules or constraints that shaped the choices, and the commits, versions, or tags covered.
1. Requests: each requested item with status (done, partial, not done) and reason.
1. Features: per feature added, changed, or fixed, marked as such: one sentence on what it gives the user, then what the user can now do, one bullet each, in product terms; end with one line naming the components it lives in, linked. Written so a reader knows the product without reading code; no function lists.
1. Architecture: the layers or boundaries the change works within, as a diagram.
1. Dependency graph: every affected component and its edges after the change; new, changed, and unchanged visually distinct, with a legend.
1. New blocks: per new component, its responsibility in one sentence, why it sits there, a flow or sequence diagram, its consumers, and its public interface only when the reader needs it.
1. Upgraded blocks: per changed component, before, now, and why.
1. Decisions: every choice the plan left open or the work departed from, with the reason.
1. Verification: what was checked and the result, what was not verified, known limitations.
1. Open items: follow-up work and next commands, such as a pending push.

Omit a section only when empty, and say so in the summary.

- Explain one change, not the whole repository; every section states something the reader needs, free of `an-dr-concept-ai-slop` signals.
- Diagrams follow `an-dr-convention-diagram`: one level each, an overview first and its parts after; run its `check-diagrams.py` on the page before building it.
- Levels for Requests and Verification: delivered or passed → `ok`; partial or unverified → `notice`; not done → `high`; failed check that ships → `critical`.
- Code only as interface signatures or the few lines an adopter writes; never implementation.

## Deliver

1. Write the page at a `change-report` path with extension `html`.
2. Build, verify, and publish it through `an-dr-files-build-report`, again after every later edit.
3. State whether verification is complete or blocked; generated HTML alone is not verified.
4. Publishing available → publish and give the link, saying when it is private to the user; otherwise name the file path.

## Rules

- The report edits nothing in the repository.
