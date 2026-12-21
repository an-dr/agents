# Quick review

One pass over the diff by the main agent, applying every criterion.

1. Judge in this order: defects, security, structure, ergonomics, host conventions, modernization. For ergonomics, reader cost, and architecture, read [checklist.md](checklist.md).
2. Apply `an-dr-concept-ai-slop` to added lines: comments restating code, options or layers with no consumer, prose padding and decoration, unchecked names, paths, or commands, template residue, context leaks in comments and docs. Deeper coherence analysis is a separate request.
3. Record each finding as it is confirmed, and state in the summary that the review was Quick.
