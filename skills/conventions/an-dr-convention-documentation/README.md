# an-dr-convention-documentation

The structure of a repository's `docs/` folder: where every kind of fact lives, so that a reader knows where to look and a writer knows where to put it.

## When it runs

A convention is read, never run. Skills load it when documentation is created, restructured, extended, or reviewed.

## How it works

Two guides for two readers. The user guide is for people who use the product or write a program that calls it; the developer guide is for people who change the product.

```mermaid
flowchart TD
  I["docs/index.md"] --> U["User guide"]
  I --> D["Developer guide"]
  D --> UC["Use cases<br/>what must keep working"]
  UC --> A["Architecture<br/>parts, concepts, flows, decisions"]
  A --> G["Design<br/>how one subsystem behaves"]
```

The names are fixed, so every repository answers the same question on the same page:

| Question                              | Page                        |
| ------------------------------------- | --------------------------- |
| What are the parts?                   | `architecture/structure.md` |
| Which rules hold everywhere?          | `architecture/concepts.md`  |
| What happens when the user does this? | `architecture/runtime.md`   |
| Why is it like this?                  | `architecture/adr/`         |
| What comes next?                      | `roadmap.md`                |

Pages are optional. A small tool may have a single `docs/index.md`, or only a README; an empty page is never created to fill the structure. Only the roadmap describes the future, so no plan is mistaken for a fact.

An image or other attachment sits in a folder named after the document that shows it: `export.md` keeps its files in `export/` beside it. Only the root `README.md` differs, keeping its files in `docs/README/`.

The documentation is enough when a newcomer, human or AI, understands the project from it without reverse-engineering the code.

## What you get

Documentation a newcomer can navigate without help, and `check-docs.py`, which finds pages in the wrong place, pages nobody links to, broken links to files and headings, attachments outside their document's folder, and ADRs whose folder does not match their state.

## Related skills

- [an-dr-dev-write-documentation](../../actions/an-dr-dev-write-documentation/README.md) — writes the pages.
- [an-dr-convention-use-case](../an-dr-convention-use-case/README.md) — the format of use cases.
- [an-dr-convention-adr](../an-dr-convention-adr/README.md) — the format of decision records.
- [an-dr-convention-layout](../an-dr-convention-layout/README.md) — the rest of the repository's folders.
