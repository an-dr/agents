---
name: an-dr-dev-explain-changes
description: Write one HTML learning guide to a change the reader will build on - an upstream bump, a merged branch, a dependency update - in concept chapters with before and now, why, what it enables for the host, and the lesson behind it. Use after a dependency or submodule bump, after merging work someone else wrote, or when the user asks what changed in something and why it matters.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-concept-ai-slop an-dr-concept-evidence-grounding an-dr-convention-diagram an-dr-convention-html-repo-style an-dr-convention-html-report an-dr-dev-analyze-changes an-dr-files-build-report
  an-dr.artifact.kind: change-guide
  an-dr.artifact.pin-latest: true
---

# Change guide

Defers: page format to `an-dr-convention-html-report` and `an-dr-convention-html-repo-style`, build and publish to `an-dr-files-build-report`. A reviewer of delivered work gets `an-dr-dev-analyze-changes` instead: that report judges a change, this guide teaches it.

## Decide

- After moving a dependency or submodule pointer, or merging work the user did not write → offer the guide in one line.
- The user asks what changed in something, why, or what it means for them → write it.

## Gather

Read the change's commit range, its ADRs and architecture or design docs, the changed source, and how the host repository uses the changed parts (its code and its commits since the change). Every statement follows `an-dr-concept-evidence-grounding`; a claim with no source is left out.

## Write the chapters

1. Title and lead: the subject, commit range or versions, the ADRs covered, and the one theme that runs through the change in two or three sentences. List the sources read.
1. Chapter 0, the mental model: the few rules or structures that explain most later choices, and the parts the change touches.
1. One chapter per concept, never per file or commit, each titled with what is now true and the ADR it belongs to:
   - Before and Now side by side in `brand-ba` cards: what a user of the change could and could not do, with a trimmed sample when code shows it best.
   - How it works: the mechanism, as prose, a short sample, a `brand-flow` strip, or a diagram.
   - Why: the reason this design beat the obvious alternative, from the ADR or its evidence.
   - What it enables for us, in a `brand-callout`: what the host repository can now do, naming the host commit or file that uses it when one exists.
   - Lesson, in a `brand-lesson`: the general pattern the change is an instance of, with a citable name or source. No real pattern → no lesson.
   - Known limits, when the docs or code state them.
1. What to remember: a table of each principle and the chapters it appeared in, then one sentence on the practical shift for the host.

- A sticky chapter list beside the text (`brand-cols` with `brand-sticky` on the left), stacking on a phone.
- Samples show the idea in a few lines, trimmed and marked as trimmed; never whole implementations.
- Diagrams follow `an-dr-convention-diagram`; run its `check-diagrams.py` on the page before building it.
- Plain words first, the term after it; every sentence teaches something the reader needs, free of `an-dr-concept-ai-slop` signals.

## Deliver

1. Write the page at a `change-guide` path with extension `html`.
2. Build, verify, and publish it through `an-dr-files-build-report`, again after every later edit.
3. Publishing available → publish and give the link, saying when it is private to the user; otherwise name the file path.

## Rules

- The guide edits nothing in the repository.
