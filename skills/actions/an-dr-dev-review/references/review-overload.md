# Review: overload

**Question:** must a reader take in more than the task needs?

**Read:** `an-dr-concept-ai-slop`.

## Method

For a person and for an agent loading the files:

1. Trace each main behaviour the diff changes; list the files to open and the facts to remember.
2. Report what the reader carries without need: behaviour scattered over files or flags, a unit mixing concerns, indirection with no boundary, slop, an instruction file loading detail only one task uses.
3. Apply the cut test of `an-dr-concept-ai-slop` to each added item: comments restating code, options or layers with no consumer, prose padding and decoration, unchecked names, paths, or commands, template residue, context leaks in comments and docs. Deeper coherence analysis is a separate request.

Each finding names the line, what the reader carries, and the fix.

## Findings

Only when it costs the next reader or change:

- a unit doing several jobs;
- a stale or obvious comment;
- duplicated facts, dead code, options nothing calls.

## Not findings

Complexity the problem itself requires. No numeric limit makes a finding.
