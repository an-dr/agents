---
name: an-dr-dev-design
description: Structure a DESIGN decision deeper than a quick pick with an options table, steelman, and pre-mortem before the user decides. Use when a design question turns out deeper than a quick pick.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.3.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-concept-coding-principles an-dr-convention-adr an-dr-convention-documentation an-dr-convention-use-case an-dr-dev-write-documentation
---

# Design

Defers: design principles to `an-dr-concept-coding-principles`, ADR format to `an-dr-convention-adr`, design pages to `an-dr-convention-documentation`, use cases to `an-dr-convention-use-case`, writing to `an-dr-dev-write-documentation`.

## Process

1. Frame in one paragraph: what is decided, which constraints and existing ADRs bound it, which use cases it serves or could break, what done looks like.
2. Build the options table: 2–4 real options, no strawmen.
3. Argue the strongest case for the option you would reject; if it wins, change the recommendation.
4. Pre-mortem the favourite ("shipped, failed six months later — why?"): top 2–3 failure stories and what detects each early.
5. Record each unresolved choice as a question of the running workflow first, so exploring the next does not lose it.
6. Present options with tradeoffs as an `an-dr-ai-use-user-interface` question; the user picks. Never a single "correct" solution.
7. Record a lasting decision as an ADR through `an-dr-dev-write-documentation`, close its question with `answer-question`, and put the resulting design in the topic's design doc.

## Options table

| Option | Complexity | Reversibility | Blast radius | Effort | Main risk |
| ------ | ---------- | ------------- | ------------ | ------ | --------- |

Reversibility and blast radius weigh most: a cheap reversible choice needs little analysis, an expensive one-way door the full treatment. The Main risk column names any principle an option breaks, by its cost to the next change, and an option that adds abstraction for a need not yet present scores higher Complexity.

## Design docs

- One living page per subsystem, created on first use, placed and shaped by `an-dr-convention-documentation`; it states the current design.
- Rejected options go in the ADR's *Rejected alternatives*, not here.

## Rules

- Score axes honestly; no option exists to flatter the favourite.
- An expensive one-way door with a weak pre-mortem is not ready to present.
- The user owns the decision.
