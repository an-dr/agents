---
name: an-dr-concept-clean-dependencies
description: Clean-architecture rules for dependencies between components — an acyclic graph, source dependencies pointing inward toward policy, no layer skipping, inversion behind interfaces policy owns, and public contracts only. Use when designing or reviewing structure, adding a dependency, or judging a dependency.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.1.1"
  an-dr.type: concept
  an-dr.dependencies: PROHIBITED
---

# Concept: clean dependencies

Defers: what belongs inside a component, stability, abstraction, and their metrics to the clean-components concept; folder layout, naming, and declaration syntax to the host project's conventions.

## Scope

- A component is the smallest unit released and reused together: package, module, library, or skill.
- The rules apply to code and to anything else forming a dependency graph.

## Dependencies between components

- The dependency graph is acyclic; a cycle is broken by extracting the shared part into a component both depend on, or by inverting one arrow behind an interface the lower component owns.
- Source dependencies point inward, from mechanisms (UI, I/O, frameworks, scripts) toward policy (domain rules, use cases); inner layers know nothing of outer ones.
- A layer depends only on the layer directly beneath it, through its public contract.
- A component is used only through its documented public interface; its files, helpers, and layout are not part of it.
- When policy needs a detail, the policy owns the interface and the detail implements it.

## Violations

- A depends on B and B on A, directly or through a chain.
- A high-level component names a concrete detail it should see only as an interface.
- A caller bypasses the layer beneath it, or reaches into another component's internals.
- A shared component names or special-cases its consumers.
