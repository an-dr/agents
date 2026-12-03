# an-dr-general-improve

Makes any input better, round by round, with the user's help: a prompt, a text, a plan, a request, code, or an idea.

## When it runs

When the user asks to polish, improve, sharpen, or strengthen something they wrote.

## How it works

```mermaid
flowchart LR
  I[Input and context] --> A[Rate facts, decisions, gaps: confidence and impact]
  A --> Q[Ask up to four: lowest confidence, highest impact first]
  Q --> V[Show improved version, re-rate]
  V --> Q
  V -- all asked --> A
  Q -- user says stop --> O[Improved input, changes, open points]
```

- Every fact, decision, and gap is rated for confidence and impact; the questions run from what the agent would most likely get wrong and matters most, down to what it is sure of and matters least.
- The loop never ends on its own: once everything is asked it re-analyses the improved input, until you say stop.
- The improved version is shown after every round.
- Every question offers the agent's assumed answer, so a quick yes is cheap.
- Nothing is invented: what stays unknown is listed as an open point.

## What you get

The whole improved input, a one-line-per-change list, and the open points with the assumption used for each.

## Related skills

- [an-dr-general-collect-input](../an-dr-general-collect-input/README.md) — interviews for input before doing a task, rather than improving the input itself.
