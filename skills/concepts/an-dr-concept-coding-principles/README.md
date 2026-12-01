# an-dr-concept-coding-principles

The classic code-design principles — SOLID, DRY, KISS, and YAGNI — stated as tests of cost, with the tensions between them.

## When it runs

A concept is read, never run. Skills load it when weighing design options, writing code, or reviewing a diff for structure, duplication, or needless complexity.

## How it works

```mermaid
flowchart LR
  S[SOLID] --> J{Next change cheaper?}
  D[DRY] --> J
  K[KISS] --> J
  Y[YAGNI] --> J
  J -- yes --> A[Apply]
  J -- no --> L[Leave as is]
```

- SOLID shapes units and contracts.
- DRY counts knowledge that changes together, not similar-looking text, and waits for real repeated uses before abstracting.
- KISS and YAGNI keep indirection and generality tied to a present need.
- A tensions table settles conflicts such as DRY versus KISS and OCP versus YAGNI.

## What you get

One shared vocabulary for design options, writing defaults, and review findings, with a rule for when each principle does not apply.

## Related skills

- [an-dr-dev-design](../../actions/an-dr-dev-design/README.md) — scores options against the principles.
- [an-dr-convention-code](../../conventions/an-dr-convention-code/README.md) — writing defaults that apply them.
- [an-dr-dev-review](../../actions/an-dr-dev-review/README.md) — reports violations that cost the next change.
