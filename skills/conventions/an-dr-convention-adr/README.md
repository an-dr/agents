# an-dr-convention-adr

The format and lifecycle of an architecture decision record: where it lives, how it is numbered, what it contains, and when it may still change.

## When it runs

A convention is read, never run. Skills load it when writing, editing, superseding, or reviewing an ADR; `scripts/adr-new.py` creates one with the next number and the section skeleton.

## How it works

One ADR records one genuinely architectural decision — lasting, hard to reverse, or shaping module boundaries. Tactical and tooling choices get none. Each lives at `docs/developer-guide/architecture/adr/ADR-NNN-<slug>.md` with four short sections: Problem, Decision, Rationale, Rejected alternatives.

```mermaid
stateDiagram-v2
  direction LR
  [*] --> Draft
  Draft --> Active
  Draft --> Proposed
  Proposed --> Active: accepted
  Proposed --> Archived: rejected
  Active --> Archived: replaced, cancelled
```

An integrated ADR is immutable except for its status line, because others have read it. A changed decision is a new ADR that replaces the old one whole and restates what still holds, so a reader never combines two ADRs to learn what applies. Both link to each other, and the old one gains its "Superseded by" line and moves to `adr/archived/` in the same commit.

Cancelled decisions and rejected proposals go to the same folder, each with its reason, so nobody proposes them again unaware. The main folder then holds only what applies or is still being considered.

Code names an ADR by its ID, `ADR-NNN`, which a move never changes.

## What you get

A decision history that stays readable: numbered contiguously, never silently rewritten, and committed as ordinary repository content.

## Related skills

- [an-dr-dev-design](../../actions/an-dr-dev-design/README.md) — decides when a decision deserves an ADR.
- [an-dr-convention-documentation](../an-dr-convention-documentation/README.md) — the documentation ADRs are part of.
