# an-dr-dev-write-documentation

Writes or updates human-facing project documentation — guides, design and architecture prose, ADRs — placing each fact in its one home and checking it against the layer above.

## When it runs

Whenever a change needs its documentation written or updated, before the code.

## How it works

Each fact has one home:

```mermaid
flowchart TD
  U["Use cases — what must keep working"] --> A["Architecture — concepts, boundaries, guarantees"]
  A --> D["Design — one subsystem's behaviour contracts"]
  D --> C["Code doc comments — local reasons"]
  R["README — orientation and links"] -.-> U
```

- **Timing.** The docs are updated before the behaviour changes and delivered together.
- **When.** Any change to a public interface, architecture, or observable behaviour is documented in the same delivery. An ordinary refactoring or an already-correct document is left alone.
- **How.** It describes what the system does now, in present tense and the file's established style. Every sentence passes the slop cut test. A lasting architectural decision becomes an ADR.
- **Checked.** Markdown is formatted and checked, every internal link resolves, and each layer is checked against the one above it.

## What you get

Documentation that matches the code, with one place to change each fact.

## Related skills

- [an-dr-convention-markdown](../../conventions/an-dr-convention-markdown/README.md) — the file format.
- [an-dr-dev-write-readme](../an-dr-dev-write-readme/README.md) — README rewrites.
- [an-dr-convention-documentation](../../conventions/an-dr-convention-documentation/README.md) — where each fact goes.
- [an-dr-convention-use-case](../../conventions/an-dr-convention-use-case/README.md) — the top layer.
