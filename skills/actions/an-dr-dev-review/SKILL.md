---
name: an-dr-dev-review
description: Review a diff for defects, security, missing or weakened tests, documentation, structure, conventions, slop, outdated patterns, and a branch's commit history, in one quick pass or one focused pass per topic, and render the findings as an HTML report. Use on a change, on a whole branch against its base, or when the user requests a code review.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "2.1.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-concept-ai-slop an-dr-concept-clean-components an-dr-concept-clean-dependencies an-dr-concept-coding-principles an-dr-concept-evidence-grounding an-dr-convention-code an-dr-convention-documentation an-dr-convention-html-repo-style an-dr-convention-html-report an-dr-convention-layout an-dr-convention-commit an-dr-dev-test an-dr-files-find-destination an-dr-git-modify-history
  an-dr.artifact.kind: code-review
  an-dr.artifact.pin-latest: true
---

# Code review

Defers: what must be tested to `an-dr-dev-test`, documentation to `an-dr-convention-documentation`, structure to `an-dr-concept-clean-dependencies` and `an-dr-concept-clean-components`, design to `an-dr-concept-coding-principles`, evidence to `an-dr-concept-evidence-grounding`, slop to `an-dr-concept-ai-slop`, report format to `an-dr-convention-html-report`.

## Select the diff

- A change: uncommitted changes, or the last commit when clean.
- A whole branch: the branch against its base.
- Requested: the range or codebase the user names.

## Choose the mode

- Quick: one pass over every criterion. Recommend for a small or low-risk change.
- Multipass, experimental: one fresh-context pass per topic, then merged; several times the tokens. Recommend for a whole branch, or a change to security, data, concurrency, or a contract.
- User requests a review without naming a mode → offer both, the recommended one first, as an `an-dr-ai-use-user-interface` question that states the token cost.
- Mode named by the user or by the calling skill → use it without asking. A request limited to one concern, or no user to answer → Quick.
- Choosing Multipass accepts its subagents, not the doubt pass.

## Create the review

From the reviewed repository:

```sh
python <skill>/scripts/review-start.py --reference '<branch-or-ref>' \
  --scope <direct|verify|summary|requested> \
  --find-destination-skill <an-dr-files-find-destination>
```

Writes the JSON record and prints its path. Review state and reports stay local unless the user asks otherwise.

## Run the checks

Once per review, in either mode:

```sh
python <an-dr-convention-layout>/scripts/check-layout.py --path <repository>
python <an-dr-convention-documentation>/scripts/check-docs.py --path <repository>
python <skill>/scripts/check-weakening.py [--reference <base>] [--staged]
python <an-dr-git-modify-history>/scripts/check-commits.py --base <base>   # a whole branch only
```

- Layout: one row per misplaced file or folder, judged by `an-dr-convention-layout` and its reference for the project type. Error in a path the diff adds or moves → finding; elsewhere → summary, as existing layout debt.
- Documentation: misplaced, unlisted, or empty pages and broken links, for a repository that follows `an-dr-convention-documentation`; judged in the Documentation topic.
- Weakening: added suppressions, skipped tests, stubs, deleted test files, and files losing more assertion lines than they gain. Row the diff does not justify in its own text or commit message → `high` finding; justified → summary.
- Commits: size, reverts, unfinished commits, and work files, per commit; judged in the History topic.
- Each exits `1` when it reports a problem.

## Judge

Quick → follow [references/quick.md](references/quick.md). Multipass → follow [references/multipass.md](references/multipass.md). Both judge by these topics, each with its criteria in its own file:

| Topic                                               | Question                                                            |
| --------------------------------------------------- | ------------------------------------------------------------------- |
| [Correctness](references/review-correctness.md)     | Does it break anything, here or elsewhere, or open a security hole? |
| [Testing](references/review-testing.md)             | Would a test notice if it broke?                                    |
| [Documentation](references/review-documentation.md) | Is it still true, and enough for a newcomer?                        |
| [Structure](references/review-structure.md)         | Is each part in the right place and shape?                          |
| [Conventions](references/review-conventions.md)     | Does it follow this repository's rules and current idioms?          |
| [Understanding](references/review-understanding.md) | Is what a reader needs there, and clear?                            |
| [Overload](references/review-overload.md)           | Must a reader take in more than the task needs?                     |
| [History](references/review-history.md)             | Is each commit one complete step? A whole branch only.              |

In both modes:

- Every finding: tight file location and concrete recommendation.
- Report defects, scope errors, missing tests or docs; not writing preferences or taste.
- Rewriting code the change did not make wrong is a finding.
- Confirmed slop → the `slop` section, never improvements, with the line and its cost to a reader; priority `high`. Slop that also hides a defect or wrong claim → `critical` or `high` finding instead.

## Record sections

Use `review-note.py` for every change:

```sh
python <skill>/scripts/review-note.py --review-path <json> \
  --section critical --file src/app.py --line 42 \
  --text '<problem>' --recommendation '<concrete fix>'

python <skill>/scripts/review-note.py --review-path <json> \
  --section verdict --decision changes-required --text '<rationale>'
```

- Finding sections `critical`, `high`, `slop`, `improvement` get IDs `CR.N`, `HI.N`, `SL.N`, `IM.N`; positives `PO.N`.
- `--section summary` takes only `--text`; summary and verdict are singletons, updated rather than appended.
- Before attaching a diagram with `--diagram` or `--diagram-path`, read [references/diagrams.md](references/diagrams.md).

## Doubt a decision

A decision is non-trivial when it adds branching, crosses a module or service boundary, claims a property the compiler cannot check (thread safety, idempotence, ordering), or cannot be undone (migration, public contract, deploy).

- Diff holds a non-trivial decision → offer one doubt pass for it, once, as an `an-dr-ai-use-user-interface` confirmation, since it spawns a subagent.
- Accepted → follow [references/doubt.md](references/doubt.md).

## Render and report

```sh
python <skill>/scripts/review-render.py --review-path <json> \
  --html-report-skill <an-dr-convention-html-report> \
  --html-style-skill <an-dr-convention-html-repo-style> \
  --find-destination-skill <an-dr-files-find-destination>
```

Writes one self-contained `.html` beside the JSON, pins both as the latest review through `an-dr-files-find-destination`, and renders diagrams offline.

- In chat: critical findings and verdict by `an-dr-ai-use-user-interface`'s text levels, plus paths of the HTML and its latest copy.

## Rules

- JSON is the canonical record; never hand-edit it or the HTML, so sections, IDs, and numbering stay valid.
- Judge by reading the diff; build or run tests only on user request; report missing coverage as a finding.
- Return fixes to implementation.
- Never weaken tests or expand scope to make the review pass.
