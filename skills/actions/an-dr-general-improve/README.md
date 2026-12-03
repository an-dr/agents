# an-dr-general-improve

Makes any input better with the user's help: a prompt, a text, a plan, a request, code, or an idea.

## When it runs

When the user asks to polish, improve, sharpen, or strengthen something they wrote.

## How it works

```mermaid
flowchart LR
  I[Input and context] --> A[Purpose, audience, candidate fixes]
  A --> R[Rank by impact, then low confidence]
  R --> Q[Ask up to four]
  Q --> R
  Q -- done or stop --> O[Improved input, changes, open points]
```

- Confident fixes are applied without asking; questions go to what the agent would most likely get wrong.
- Every question offers the agent's assumed answer, so a quick yes is cheap.
- Nothing is invented: what stays unknown is listed as an open point.

## What you get

The whole improved input, a one-line-per-change list, and the open points with the assumption used for each.

## Related skills

- [an-dr-general-collect-input](../an-dr-general-collect-input/README.md) — interviews for input before doing a task, rather than improving the input itself.
