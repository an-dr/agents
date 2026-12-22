# Review: understanding

**Question:** is what a reader needs there, and clear?

## Method

1. Explain what the change does and why, from the repository alone.
2. Report each place that needed a guess or that the code contradicts: misleading name, hidden side effect, missing reason, unexplained exception, hollow prose, reference only a conversation resolves.

Each finding names the line, what the reader must know or would get wrong, and the fix.

## Findings

Also when the code is correct:

- a public interface that is not obvious to call correctly or is easy to call wrongly, or that has no useful doc comment;
- a name that does not say what it does, that describes a previous design or removed code, or that stands for two concepts;
- control flow that cannot be followed top to bottom without holding hidden state in mind;
- a change a reader unfamiliar with it cannot understand from the code and its inline docs alone.

## Not findings

Complexity the problem itself requires. No numeric limit makes a finding.
