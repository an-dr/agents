---
name: an-dr-concept-clean-components
description: Clean-architecture component principles — cohesion by REP, CCP, and CRP and the tension between them, stability by SDP, abstraction by SAP, and the instability, abstractness, and main-sequence distance metrics. Use when deciding what belongs in a component, splitting or merging components, or judging whether a component is stable and abstract enough for its dependents.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: concept
  an-dr.dependencies: PROHIBITED
---

# Concept: clean components

Defers: acyclic graphs, dependency direction, layers, and contracts between components to the clean-dependencies concept; folder layout and declaration syntax to the host project's conventions.

## Scope

- A component is the smallest unit released and reused together: package, module, library, or skill.
- The principles come from Part IV of Robert C. Martin's Clean Architecture and apply to code and to anything else forming a dependency graph.

## Cohesion: what goes inside

- **REP, reuse/release equivalence.** The unit of reuse is the unit of release: one owner, a stated purpose, a boundary a consumer can name, and versioned changes a consumer can choose to adopt.
- **CCP, common closure.** What changes together for the same reason at the same time sits together; what changes for different reasons sits apart. A change request touches one component. A component serves one actor; two actors wanting different changes means a split.
- **CRP, common reuse.** What is used together sits together; a consumer is not exposed to changes in parts it does not use. A contract exposes the smallest interface a consumer needs, and every dependency serves the component's main purpose; one used by a rare branch belongs in a separate component or optional extension.
- **Tension.** REP and CCP grow components; CRP shrinks them. Favouring two costs the third: without REP, reuse is hard; without CCP, one change touches many components; without CRP, consumers release for changes they never use. Early work leans on CCP; reuse pulls toward REP as the work matures.

## Coupling: stability and abstraction

- **SDP, stable dependencies.** Depend in the direction of stability: a component depends only on components more stable than it. A component meant to change easily is never depended on by one that is hard to change.
- **SAP, stable abstractions.** A component is as abstract as it is stable: a stable component exposes interfaces and policy so it can be extended without change; an unstable component holds the concrete detail.

## Metrics

| Metric         | Formula                      | Reads                                      |
| -------------- | ---------------------------- | ------------------------------------------ |
| Fan-in         | components depending on it   | responsibility it carries                  |
| Fan-out        | components it depends on     | dependence on others                       |
| Instability I  | Fan-out / (Fan-in + Fan-out) | 0 maximally stable, 1 maximally unstable   |
| Abstractness A | abstract parts / all parts   | 0 fully concrete, 1 fully abstract         |
| Distance D     | \|A + I − 1\|                | 0 on the main sequence, 1 farthest from it |

- SDP holds when I falls along every arrow: a component's I exceeds the I of everything it depends on.
- The main sequence is the line A + I = 1; most components sit on or near it.
- **Zone of Pain**, near A = 0 and I = 0: concrete and heavily depended on, so every change is expensive. Harmless only for parts that do not change, such as a standard library or a stable schema.
- **Zone of Uselessness**, near A = 1 and I = 1: abstract parts nobody depends on, usually leftovers.
- For a skill or document, abstract parts are rules, contracts, and formats others build on; concrete parts are procedures, commands, and scripts.

## Violations

- One component changes for unrelated reasons, or one change request edits many components.
- A consumer carries a dependency, or receives releases, for parts it never uses.
- A component has no named owner, purpose, or boundary, yet others reuse it.
- An arrow points from a more stable component to a less stable one.
- A stable component is concrete; an unstable one is all abstraction.
- A volatile component sits in the Zone of Pain, or a component sits in the Zone of Uselessness.
