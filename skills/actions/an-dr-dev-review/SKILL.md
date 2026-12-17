---
name: an-dr-dev-review
description: Review a diff for defects, security issues, weakened checks, structure, convention violations, and outdated patterns, recording findings in a JSON record rendered to HTML, and offer a fresh-context doubt pass on a non-trivial decision. Use on a change, on a whole branch against its base, or when the user requests a code review.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "2.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-concept-ai-slop an-dr-concept-clean-components an-dr-concept-clean-dependencies an-dr-concept-coding-principles an-dr-concept-evidence-grounding an-dr-convention-code an-dr-convention-html-repo-style an-dr-convention-html-report an-dr-convention-layout an-dr-convention-commit an-dr-files-find-destination
  an-dr.artifact.kind: code-review
  an-dr.artifact.pin-latest: true
---

# Code review

Defers: structure and dependencies to `an-dr-concept-clean-dependencies` and `an-dr-concept-clean-components`, design principles to `an-dr-concept-coding-principles`, evidence to `an-dr-concept-evidence-grounding`, slop to `an-dr-concept-ai-slop`, report format to `an-dr-convention-html-report`.

## Select the diff

| Situation      | Diff                                               |
| -------------- | -------------------------------------------------- |
| A change       | Uncommitted changes, or the last commit when clean |
| A whole branch | The branch against its base                        |
| Requested      | Range or codebase named by the user                |

## Judge

- Order: defects, security, structure, ergonomics, host conventions, modernization.
- Every finding: tight file location and concrete recommendation.
- Report defects, scope errors, missing tests or docs; not writing preferences or taste.
- A commit over the size of `an-dr-convention-commit`, or with more than one purpose, is a structure finding naming how to split it.
- A change that leaves callers, names, tests, or documentation it made wrong is a finding; so is rewriting code the change did not make wrong.
- Host conventions override general preferences.
- For ergonomics, reader cost, and architecture findings, read [references/checklist.md](references/checklist.md).

Judge placement of added files and folders by `an-dr-convention-layout` and its reference for the project type:

```sh
python <an-dr-convention-layout>/scripts/check-layout.py --path <repository>
```

Prints one row per layout finding; exit `1` on any error. Error in a path the diff adds or moves → finding; errors elsewhere → summary, as existing layout debt.

## Create the review

From the reviewed repository:

```sh
python <skill>/scripts/review-start.py --reference '<branch-or-ref>' \
  --scope <direct|verify|summary|requested> \
  --find-destination-skill <an-dr-files-find-destination>
```

Takes a `code-review` path from `an-dr-files-find-destination` and writes a schema-versioned JSON record there from `assets/review-template.json`. Review state and reports stay local unless the user asks otherwise.

## Check for weakening

```sh
python <skill>/scripts/check-weakening.py [--reference <base>] [--staged]
```

Lists added suppressions, skipped tests, stubs, deleted test files, and files that lose more assertion lines than they gain; exit `1` on any. Each row the diff does not justify in its own text or commit message → `high` finding; a justified one → summary.

## Judge for slop

- Apply `an-dr-concept-ai-slop` to added lines: comments restating code, options or layers with no consumer, prose padding and decoration, unchecked names, paths, or commands, template residue, context leaks in comments and docs.
- Each confirmed instance → its own `slop` section, never among improvements, with the line and its cost to a reader; priority `high`.
- Item that also hides a defect or wrong claim → `critical` or `high` finding instead.
- Deeper coherence analysis is a separate request.

## Record sections

Use `review-note.py` for every change:

```sh
python <skill>/scripts/review-note.py --review-path <json> \
  --section critical --file src/app.py --line 42 \
  --text '<problem>' --recommendation '<concrete fix>'

python <skill>/scripts/review-note.py --review-path <json> \
  --section summary --text '<summary>'

python <skill>/scripts/review-note.py --review-path <json> \
  --section verdict --decision changes-required --text '<rationale>'
```

- Finding sections `critical`, `high`, `slop`, `improvement` get IDs `CR.N`, `HI.N`, `SL.N`, `IM.N`; positives `PO.N`.
- Summary and verdict are singletons, updated rather than appended.
- Before attaching a diagram with `--diagram` or `--diagram-path`, read [references/checklist.md](references/checklist.md).

## Doubt a decision

A decision is non-trivial when it adds branching, crosses a module or service boundary, claims a property the compiler cannot check (thread safety, idempotence, ordering), or cannot be undone (migration, public contract, deploy).

- Diff holds a non-trivial decision → offer one doubt pass for it, once, as an `an-dr-ai-use-user-interface` confirmation; run it only on acceptance, since it spawns a subagent.
- Give a fresh-context subagent the decision stated as a claim, the diff hunks, and the files they touch; never the conversation or the author's reasoning.
- Instruct it to disprove the claim: a failing input, a broken caller, a violated invariant, each with a path.
- Record each counter-example it backs with evidence as a finding of its severity; an unsupported doubt is dropped, and a claim it cannot disprove stands, noted in the summary.

## Render and report

```sh
python <skill>/scripts/review-render.py --review-path <json> \
  --html-report-skill <an-dr-convention-html-report> \
  --html-style-skill <an-dr-convention-html-repo-style> \
  --find-destination-skill <an-dr-files-find-destination>
```

Writes one self-contained `.html` beside the JSON, pins both as the latest review through `an-dr-files-find-destination`, orders sections verdict, summary, critical, high, slop, improvements, positives, and renders diagrams offline through `an-dr-convention-html-report`'s embed script.

- HTML only; no Markdown review.
- In chat: critical findings and verdict by `an-dr-ai-use-user-interface`'s text levels, plus paths of the HTML and its latest copy; a local inspection artifact.

## Rules

- JSON is the canonical record; never hand-edit it or the HTML, so sections, IDs, and numbering stay valid.
- Judge by reading the diff; build or run tests only on user request; report missing coverage as a finding.
- Return fixes to implementation.
- Never weaken tests or expand scope to make the review pass.
