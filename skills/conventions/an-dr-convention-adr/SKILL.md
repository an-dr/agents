---
name: an-dr-convention-adr
description: The format and lifecycle of an architecture decision record — location, numbering, section template, and when an ADR is a draft, proposed, active, or archived. Use when writing, editing, superseding, or reviewing an ADR; adr-new.py in this skill creates the file.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "2.0.0"
  an-dr.type: convention
  an-dr.dependencies: PROHIBITED
---

# Convention: ADR

## Scope

- One genuinely architectural decision per ADR: lasting consequences, hard to reverse, or shaping module boundaries.
- Tactical and tooling choices have no ADR.

## Location and name

- `docs/developer-guide/architecture/adr/ADR-NNN-<slug>.md`, numbered contiguously from `001`. A repository that already keeps its ADRs in another folder continues there.
- Active and proposed ADRs are directly in that folder, archived ones in its `archived/` subfolder.
- A series taken over from another project keeps its numbers behind a prefix: `ADR-<PREFIX>-NNN-<slug>.md`, prefix in capitals.
- The ID (`ADR-NNN`) is the ADR's permanent name: never reused, unchanged by a move. Code and other text name an ADR by it; a documentation page may link it to the file.
- A deliverable, committed as ordinary repository content.

## Template

```markdown
# ADR-NNN: <title>

## Problem

## Decision

## Rationale

## Rejected alternatives
```

Every section is short.

## Lifecycle

- An ADR under consideration has the line `Proposed.` under its title and binds nobody. Accepting it removes the line; an integrated proposal changes in nothing else.
- Any other ADR is active or archived, never partly either: active means all of it applies, archived means none of it does.
- An archived ADR has one line under its title that says why:
  - `Superseded by ADR-NNN.`, linked: another ADR replaced it;
  - `Cancelled: <reason>`: it applied, and was dropped without a replacement;
  - `Rejected: <reason>`: it was proposed and never applied.
- An integrated ADR is immutable except for its status line and the move to `archived/`; a changed decision is a new ADR that supersedes it.
- An ADR is superseded whole. When only a part changes, the new ADR decides the whole subject again and restates what still holds; one new ADR may supersede several.
- Archiving is one commit: the ADR gains its line, moves to `archived/`, and changes nowhere else except in relative links the move breaks; pages that link to it follow the move or link to the successor. A successor states `Supersedes ADR-NNN.` under its title, linked.
- An ADR still on the current feature branch is a draft, since no one else has read it: a later decision on the branch edits it in place.
- The ADRs a branch adds are numbered contiguously; none supersedes, contradicts, or renames another from the same branch.

## Script

- `scripts/adr-new.py` creates `ADR-NNN-<slug>.md` in the folder that holds the repository's ADRs, or in the one above when there is none, with the next number no ADR has, archived ones included, and the section skeleton.
