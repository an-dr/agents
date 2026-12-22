---
name: an-dr-dev-write-documentation
description: Write or update human-facing project documentation, including design and architecture prose, before the code changes. Use for documentation content and structure; Markdown mechanics and README rewrites have their own skills.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.3.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-concept-ai-slop an-dr-convention-adr an-dr-convention-diagram an-dr-convention-documentation an-dr-convention-markdown an-dr-convention-use-case
---

# Documentation writing

Defers: where a fact goes and what each page holds to `an-dr-convention-documentation`, Markdown format to `an-dr-convention-markdown`, diagrams to `an-dr-convention-diagram`, use cases to `an-dr-convention-use-case`, ADR format to `an-dr-convention-adr`, README rewrites to their own entry skill.

## Scope

- In scope: `docs/`, README files, project guides. Out: agent-loaded instructions.
- Update documentation before the behaviour change; deliver both together.
- Public interface, architecture, or observable behaviour changed → document in the same delivery; where use cases exist, update the capability's.
- Ordinary refactoring → no documentation update.
- Already-correct document → leave it alone.

## Write

1. Read the target, its index, and the existing source of authority.
2. Place each fact in the home `an-dr-convention-documentation` gives it, linked elsewhere. Restructuring a whole `docs/` folder is its own task: propose it, do not mix it into another change.
3. Write what the system does now: what it is, how to use it, then why. Present tense, plans only in the roadmap, match the file's established style.
4. Apply `an-dr-concept-ai-slop`'s cut test to every sentence, section, and example; remove restatement, padding, decoration, unverified specifics, and prose repeating a table or example.
5. Register a new page in its folder's `index.md`, with a line on when to read it; the first page of a folder brings the index with it. Without an index, register it where readers look.
6. Lasting architectural decision → ADR; first read [references/adr.md](references/adr.md).

## Verify

Format and check every `.md` file written or touched:

```sh
python <an-dr-convention-markdown>/scripts/format-markdown.py --path <file-or-directory>
python <an-dr-convention-markdown>/scripts/check-markdown.py --path <file-or-directory>
python <an-dr-convention-diagram>/scripts/check-diagrams.py --path <file-or-directory>
python <an-dr-convention-documentation>/scripts/check-docs.py --path <repository>
```

The formatter prints each file it changed; the checkers exit non-zero on a violation. A diagram over budget is split as `an-dr-convention-diagram` describes, never squeezed under the numbers by dropping what the reader needs. Fix what they report and relay the result.

- `check-docs.py`: a finding on a page this change adds, moves, or links → fix it; elsewhere → report it as existing documentation debt.
- Update every reference to a moved page, also in code, scripts, and agent instructions.
- Check claims against the layer above: architecture against ADRs and user intent, design against architecture, code against design.
- Newcomer test: answer the newcomer questions of `an-dr-convention-documentation` for the parts this change touches, or for the whole project when its documentation is new or restructured. An answer that needs the code is a gap: fill it, or report it.
- New or restructured documentation of a whole project: offer the user a run of the newcomer test by a fresh agent, because the writer already knows the answers.
  - Give it a copy that holds only the documentation, so that it cannot read the code.
  - Beside the newcomer questions, ask five to eight concrete tasks from this project: a change to make, a fault to trace, where a piece of state is kept.
  - Have it mark each answer as stated, inferred, or not found, and list contradictions.
  - Check its concrete answers against the code before reporting: a confident wrong answer means that a page is wrong or misleading.
- Check counts and field layouts; no two documents state one fact differently.
- Behaviour contract and code disagree → report the contradiction with evidence of which may be stale; never silently pick a side; ask the user through `an-dr-ai-use-user-interface` when the decision is needed. The written contract normally governs, but abandoned documentation may be stale.
