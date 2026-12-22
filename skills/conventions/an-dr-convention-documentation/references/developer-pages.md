# Developer pages

What each page of `docs/developer-guide/` holds. Every page opens with one or two sentences that say what it covers.

## `index.md`

The reading order for a newcomer: use cases, structure, concepts, runtime, then the design page of the subsystem they will change.

## A folder's `index.md`

One or two sentences on what the folder answers, then its pages, each with a line that says when to read it. `architecture/index.md` also links the `adr/` folder, which covers `adr/archived/`.

## `architecture/structure.md`

The static parts by the [C4 model](https://c4model.com/), one section and one diagram per level:

1. **Context**: the system, the people who use it, and the systems it relies on.
2. **Containers**: what runs or is deployed separately, its technology, and what crosses between containers.
3. **Components**: the major parts of each container that needs it, each with one responsibility and its place in the source tree.

- A project with one container skips that level.
- The code level is left out: it changes with every refactoring and the code shows it.
- The source tree is described here once, by folder and responsibility.

## `architecture/concepts.md`

Patterns and rules that hold across parts: terms with a project-specific meaning, how errors, state, concurrency, configuration, and security are handled, which way dependencies point, and the guarantees given to users. One section per concept: the rule, where it applies, and the ADR behind it when there is one.

## `architecture/runtime.md`

The main flows, one section each: what triggers it, a sequence diagram or numbered steps through the parts named in `structure.md`, and what happens on failure. The flows shown are the ones a newcomer must know to change the system safely, not every flow.

## `design/<subsystem>.md`

The behaviour contract of one subsystem. Sections in this order, omitting one with nothing to say:

1. Title, and one line linking the ADRs that decided it
2. **Purpose**: what it is responsible for, and what it is not
3. **Behaviour**: what it does, in terms its callers observe
4. **Interfaces**: what it accepts and provides, and who calls it
5. **Failure cases**: what goes wrong and what the caller sees
6. **Limits**: what it does not do

An open gap is marked `TODO`. Rejected options are in the ADR.

## `roadmap.md`

- Planned work in the order it will be done, in stages where it is large.
- Each entry has an observable "done when".
- Finished work leaves the page: its result is in the other pages and the changelog.
- What is out of scope is listed, with the reason.

## `techdebt.md`

A table of known problems in what exists: ID, description, source file, and the test that shows it when there is one. A problem chosen for fixing gets a roadmap entry; its row goes when the fix lands.
