---
name: an-dr-convention-documentation
description: The structure of a repository's docs folder — a user guide and a developer guide with fixed page names, one home for each kind of fact, and what must be covered so a newcomer understands the project. Use when creating, restructuring, extending, or reviewing project documentation; check-docs.py in this skill checks it.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: convention
  an-dr.dependencies: an-dr-convention-adr an-dr-convention-diagram an-dr-convention-markdown an-dr-convention-use-case
---

# Convention: documentation

Owns: everything under `docs/`. Defers: ADRs to `an-dr-convention-adr`, use cases to `an-dr-convention-use-case`, diagrams to `an-dr-convention-diagram`, Markdown to `an-dr-convention-markdown`.

## Structure

```text
docs/
  index.md                  what the project is, and which guide is for whom
  user-guide/
    index.md
    <topic>.md              one feature or task
    <topic>/                attachments of <topic>.md
    reference/<contract>.md command line, settings, file formats, protocols
    troubleshooting.md
  developer-guide/
    index.md                reading order for a newcomer
    roadmap.md
    techdebt.md
    use-cases/
      index.md
      <area>.md
    architecture/
      index.md
      structure.md
      concepts.md
      runtime.md
      adr/                  decisions that apply
        archived/           superseded, cancelled, and rejected ones
    design/
      index.md
      <subsystem>.md
    contributing/
      index.md
      <topic>.md
  README/                   attachments of the root README.md
```

- User: someone who uses the product, or writes a program that calls it. Developer: someone who changes the product itself.
- A page has one audience. A fact both need lives with the audience that acts on it; the other guide links to it.
- Names are fixed; pages are optional. A subject the project does not have gets no page, and no page is a placeholder.
- The smallest set is `docs/index.md`. A project whose README says everything needs no `docs/`.
- A page that outgrows its file becomes a folder of the same name with an `index.md` (`structure.md` → `structure/index.md`). Its attachments move to `<name>/index/`. `user-guide/` may group topics in folders.
- Every folder of `developer-guide/` that holds pages has an `index.md`, except `adr/` and `adr/archived/`, where the numbered file names are the list. The guide's own index links to those indexes instead of repeating their lists.
- Every page is linked from an `index.md` in its folder or a folder above; a link to a folder without an `index.md` lists the pages directly in it.
- An attachment (an image or any other file that is not a page) lives in the folder named after its document, beside it: `<path>/<name>.md` keeps its attachments in `<path>/<name>/`, so `docs/index.md` uses `docs/index/`. The one exception is the root `README.md`, which uses `docs/README/`.
- An attachment several documents show lives with one of them; the others link to it. It moves with its document.
- File and folder names are lowercase kebab-case, except ADRs, their attachment folders, and `docs/README/`.
- A page's title is its name for everything outside `docs/`: unique among the pages, and changed only together with each place that uses it. An entry with an ID (`ADR-NNN`, `UC-AREA-NN`, `BUG-NNN`) is named by the ID, which never changes.
- A repository that arranged its documentation before adopting this convention keeps its arrangement until it is restructured as a whole; a new page sits beside the pages of its kind.

## Where a fact goes

| Question                                          | Home                            | Present when                                        |
| ------------------------------------------------- | ------------------------------- | --------------------------------------------------- |
| How do I do this with the product?                | `user-guide/<topic>.md`         | the README does not cover it                        |
| What exactly does the product accept and produce? | `user-guide/reference/`         | users or programs rely on a command, format, or API |
| What do I do when it fails?                       | `user-guide/troubleshooting.md` | a failure has a known remedy                        |
| What must keep working, and for whom?             | `developer-guide/use-cases/`    | the product has users                               |
| What are the parts, and where are the boundaries? | `architecture/structure.md`     | there is a developer guide                          |
| Which rules and patterns hold everywhere?         | `architecture/concepts.md`      | a rule spans several parts                          |
| What happens, step by step, in the main flows?    | `architecture/runtime.md`       | a flow crosses parts, processes, or threads         |
| Why was this lasting choice made?                 | `architecture/adr/`             | an architectural decision was made                  |
| How must one subsystem behave?                    | `design/<subsystem>.md`         | the behaviour is not evident from its interface     |
| How do I build, test, and release it?             | `CONTRIBUTING.md`               | someone else can contribute                         |
| The same, too long for `CONTRIBUTING.md`          | `contributing/<topic>.md`       | a topic such as CI needs its own page               |
| What is wrong with it today?                      | `techdebt.md`                   | a known problem stays in the product                |
| What comes next?                                  | `roadmap.md`                    | work is planned                                     |
| Why is this piece of code written this way?       | a doc comment beside it         | the reason is not evident                           |
| What is this, and where do I start?               | `README.md`                     | always                                              |

- One home per fact; every other page links to it.
- Only `roadmap.md` describes the future. Every other page describes what exists now.

## How much is enough

- **Goal**: a newcomer, human or AI, learns from the documentation alone what the project is for, what its parts are, how they behave, and how they work together. They read code to change it, not to find out how the system works.
- **Newcomer questions**, each answered from the documentation alone:
  - What is it for, and for whom?
  - What are the parts, and what is each responsible for?
  - What happens, part by part, in each main flow, and when a step fails?
  - Where would I make a given change?
- **Limit**: pages describe behaviour, responsibilities, and reasons, not what one function or file already shows.

## Developer pages

The content of each developer page is described in [references/developer-pages.md](references/developer-pages.md).

## Check

`scripts/check-docs.py [--path <repository>]` reads the files under `docs/` that Git does not ignore and reports: a missing `index.md`, a name or place outside the structure, a page no index links to, a relative link to a missing file or heading, a page without content, an attachment outside its document's folder, and an ADR that is partly superseded, is in the wrong folder for its state, or is archived without its successor or reason. One row per finding; exits `1` on any. A repository without `docs/` passes.
