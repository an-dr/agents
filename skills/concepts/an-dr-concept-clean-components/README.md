# an-dr-concept-clean-components

The component principles of clean architecture: what belongs inside a component, and how stable and abstract it should be for the components that depend on it. Taken from Part IV of Robert C. Martin's *Clean Architecture*.

## When it runs

A concept is read, never run. Skills load it when deciding what belongs in a component, splitting or merging components, or judging whether a component is stable and abstract enough.

## How it works

Three cohesion principles pull against each other:

- **REP.** The unit of reuse is the unit of release.
- **CCP.** What changes together sits together.
- **CRP.** Consumers do not depend on parts they do not use.

REP and CCP make components bigger and CRP makes them smaller, so every boundary trades one principle against the others.

Two coupling principles set direction and shape:

- **SDP.** Depend toward stability.
- **SAP.** A stable component is abstract.

Metrics make both measurable: instability I = Fan-out / (Fan-in + Fan-out), abstractness A, and distance D = |A + I − 1| from the main sequence. The Zone of Pain (concrete and stable) and the Zone of Uselessness (abstract and unused) mark the extremes.

## What you get

A shared standard for component findings: a component changing for unrelated reasons, a consumer carrying parts it never uses, an arrow toward a less stable component, a component far from the main sequence.

## Related skills

- [an-dr-concept-clean-dependencies](../an-dr-concept-clean-dependencies/README.md) — acyclic graphs, direction, layers, and contracts between components.
- [an-dr-architecture-review-components](../../actions/an-dr-architecture-review-components/README.md) — measures components and fixes violations.
