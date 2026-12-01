---
name: an-dr-concept-coding-principles
description: The classic code-design principles — SOLID (SRP, OCP, LSP, ISP, DIP), DRY, KISS, and YAGNI — what each claims, where they pull against each other, and what a violation looks like. Use when weighing design options, writing code, or reviewing a diff for structure, duplication, or needless complexity.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: concept
  an-dr.dependencies: PROHIBITED
---

# Concept: coding principles

Principles are tests of cost, not goals: a principle applies when breaking it makes the next change more expensive.

## SOLID

| Principle                  | Claim                                                                                                            | Violation                                                                                      |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| SRP, single responsibility | A unit has one reason to change: it answers to one actor or concern.                                             | A class that formats a report and also queries the database; two teams editing the same file.  |
| OCP, open–closed           | Behaviour that is known to vary is extended by adding code at an extension point, not by editing a stable unit.  | A growing `switch` on type repeated in several places; every new variant touches core code.    |
| LSP, Liskov substitution   | A subtype or implementation honours its contract: same preconditions or weaker, same postconditions or stronger. | An override that throws `NotSupported`; a caller that checks the concrete type before calling. |
| ISP, interface segregation | A client depends only on the members it uses; interfaces are cut by client need.                                 | An implementation forced to stub half an interface; a test that mocks ten methods to use one.  |
| DIP, dependency inversion  | Policy does not depend on detail; both depend on an abstraction policy owns.                                     | Domain code constructing a database client or importing a web framework.                       |

## DRY

- Every piece of knowledge — a rule, a formula, a format, a constant with meaning — has one representation in code.
- Duplication is about knowledge, not text: two copies are duplicates when they must change together for the same reason.
- Identical-looking code that changes for different reasons is not duplication; merging it couples unrelated concerns.
- An abstraction extracted from fewer than three real uses usually guesses the wrong shape; a wrong abstraction costs more than the copy it replaced.

## KISS

- The simplest design that meets today's requirements is preferred; simple means few concepts for a reader to hold, not few lines.
- Indirection — a layer, a pattern, a generic parameter, a configuration switch — earns its place by a problem it solves now.
- Clever code that saves lines but needs explanation is not simple.

## YAGNI

- Code is written for a requirement that exists, not for one that might.
- Speculative options, hooks, plugin points, and generality are deleted or never written; adding them later, when the need is known, is cheaper than carrying a guess.
- YAGNI does not excuse skipping what the current requirement implies: error handling, tests, and documented interfaces are part of the requirement.

## Tensions

| Pair         | Resolution                                                                                                       |
| ------------ | ---------------------------------------------------------------------------------------------------------------- |
| DRY vs KISS  | Extract when the shared knowledge is real and stable; tolerate a copy while the shape is still unclear.          |
| OCP vs YAGNI | Add an extension point when variation exists or is committed, not when it is imaginable.                         |
| SRP vs KISS  | Split by reason to change, not by size; a split that makes a reader jump between files for one idea is too fine. |
| ISP vs DRY   | Narrow interfaces may repeat a member; that repetition is a contract per client, not duplicated knowledge.       |

## Violations

- A unit with two reasons to change, or one reason scattered across many units.
- The same business rule implemented in two places that have drifted.
- A premature abstraction with one implementation and no boundary behind it.
- A configuration option or parameter nothing sets.
- A subtype that breaks callers written against its parent.
