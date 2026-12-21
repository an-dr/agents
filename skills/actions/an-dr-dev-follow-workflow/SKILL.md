---
name: an-dr-dev-follow-workflow
description: Run, resume, and enforce Vibe, Spec, or Supervised along the common path and each flow's approvals. Use when the user selects a flow, .transparent-agent/progress.an-dr-agents.json exists, the handoff needs rewriting, work moves to another machine, or build iterations change.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "5.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-ai-use-wip-data an-dr-concept-lab-notebook an-dr-convention-adr an-dr-convention-branch-name an-dr-convention-commit an-dr-dev-analyze-changes an-dr-dev-debug an-dr-dev-design an-dr-dev-implement-code an-dr-dev-implement-pipeline an-dr-dev-integrate an-dr-dev-review an-dr-dev-test an-dr-dev-write-documentation an-dr-dev-write-readme an-dr-dev-write-specification an-dr-git-modify-history transparent-agent
---

# Workflow controller

Owns: the `workflow` section of the state file, `.transparent-agent/progress.an-dr-agents.json`, every flow's state, kept through `an-dr-ai-use-wip-data`, and the transitions and approvals of every flow, through `scripts/workflow.py`.

## Start or resume

1. From the host root, locate this skill relative to the active `AGENTS.md`; `<script>` below is `<skill>/scripts/workflow.py`. Every command also takes `--wip-data-skill <an-dr-ai-use-wip-data>` and `--transparent-agent-skill <transparent-agent>`, left out of the examples below. When `<transparent-agent>` is not installed, stop and tell the user to run `python scripts/install.py` in their clone of the agents repository.
2. While the state file holds a `workflow` section, run `status` first in every response and present its Markdown table verbatim, as its `user-output: verbatim` markers require. That table, not the JSON file or the conversation, decides the stage, the approvals, and open questions.
3. Command fails → quote the command and its error and stop; never reconstruct state from the file.
4. No active state → start as soon as the flow is chosen, on the branch the work returns to; it is recorded as the base. Only `--flow` is required; pass whichever of the four facts the request makes plain.

```sh
python <script> status
python <script> start --flow Vibe|Spec|Supervised [--goal '<problem>']
```

The controller's stages map onto the common path:

| Common path      | Spec and Supervised stages                                       | Vibe stages                 |
| ---------------- | ---------------------------------------------------------------- | --------------------------- |
| Request          | `INTAKE`                                                         | —                           |
| Design           | `DESIGN`                                                         | —                           |
| Plan             | `SPLIT`                                                          | —                           |
| Build iterations | `BRANCH`, then per iteration `DOCS`, `BUILD`, `VERIFY`, `COMMIT` | `BUILD`, `VERIFY`, `COMMIT` |
| Approval         | `SUMMARY`                                                        | `HANDOVER`, before `finish` |
| Handover         | `HANDOVER`                                                       | `HANDOVER`                  |

- Vibe keeps no requests or build iterations; `return-to-build` is its redo and drops the result approval.
- State from a retired flow resumes as its successor (`Detailed` → `Supervised`, `DetailedAuto` and `SpecDriven` → `Spec`); a `Quick` state is refused with instructions.

## Work by stage

- `INTAKE`, `DESIGN`, and `SPLIT` are read-only: no edit, branch, or commit. In them, read [references/planning.md](references/planning.md).
- From `BRANCH` on, read [references/phases.md](references/phases.md) for the skills and checks of the current stage, and at `SUMMARY` [references/summary.md](references/summary.md).

## Approvals

| Gate              | Stage      | Flows            | The user approves               |
| ----------------- | ---------- | ---------------- | ------------------------------- |
| `scope-approved`  | `INTAKE`   | Supervised       | the request list as complete    |
| `design-approved` | `DESIGN`   | Spec, Supervised | the design                      |
| `plan-approved`   | `SPLIT`    | Supervised       | the plan of build iterations    |
| `step-approved`   | `VERIFY`   | Supervised       | one build iteration             |
| `result-approved` | `SUMMARY`  | Spec, Supervised | the result                      |
| `result-approved` | `HANDOVER` | Vibe             | the built result, by running it |

```sh
python <script> approve --gate design-approved --note '<the user's words>'
```

- Show what is being approved, then read the user's reply: one that plainly approves passes the gate, one that asks for changes does not; when unsure, ask one `an-dr-ai-use-user-interface` confirmation.
- `--note` holds the user's words that approved it. The controller records approvals and never supplies them.
- A request recorded after the scope approval drops it. `design-approved` is refused while a question is open.

## Operate the workflow

```sh
python <script> add-question --text '<what the user must decide>'
python <script> answer-question --number 2 --answer '<the user's answer>'
python <script> dismiss-question --number 3 --answer '<why it stopped mattering>'
python <script> advance
python <script> return-to-build
python <script> switch-flow --flow Supervised
python <script> add-increment --at 2 --scope '<scope>' --description '<result>'
python <script> move-increment --number 4 --to 2
python <script> defer-increment --to 6
python <script> remove-increment --number 7
python <script> set-handoff --handoff-field next --items '<entry> | <entry>'
python <script> set-branch --work '<branch>' --base '<branch>'
python <script> add-note --kind hypothesis --text '<expected outcome>'
python <script> add-note --kind result --number 4 --text '<measured>' --items '<commit>' '<command>'
python <script> finish
```

- An increment is a build iteration.
- Every command, `status` included, renders `tmp-agent-progress.html` at the host root, excluded from git and removed at `finish` and when no state exists. Never write it by hand.
- `set-handoff` replaces one handoff field whole: `goal` takes one text; `done`, `next`, `openQuestions`, `decisions`, and `files` take entries separated by ` | ` or newlines.
- `add-note` appends to the branch notebook, kept by `an-dr-concept-lab-notebook`: kinds `hypothesis`, `result`, `dead-end`, `decision`, `correction`; `--number` names the hypothesis a result tests and is required for the entry a correction corrects; `--items` names evidence. Write entries at the handoff's checkpoints, a hypothesis before each verification run and its result after it, and a dead end whenever an approach is dropped. Nothing edits an entry; the notebook closes at `finish` and ends with the branch. Status shows the last three entries; a resuming session reads them with the handoff.
- `advance` rejects missing approvals or iterations, wrong branches, uncommitted iterations, and illegal transitions.
- `return-to-build` resumes `BUILD` for the same iteration and drops its step approval.
- `set-branch` reassigns the recorded work branch, base, or both, when they are wrong (status warns when they are equal) or the user names another target; each must exist locally or on `origin`, the two must differ, and a new base moves the base commit to their merge base. It runs from any branch.
- Before changing iterations, read [references/increments.md](references/increments.md); before `switch-flow`, read [references/switch-flow.md](references/switch-flow.md).

## Report progress

Follow the `transparent-agent` skill, whose script the controller runs; a flow changes only this:

- Never run its `start`, `wait`, `decide`, `extend an-dr-agents`, or `finish`: the controller derives them from the flow's state on every command. A question goes through `add-question`, and a decision through `set-handoff --handoff-field decisions`.
- You own the concrete work `plan` in `.transparent-agent/progress.json`: update it directly with `update --plan`, `update --next`, `update --status`, and `update --step` using specific work steps (starting empty or with discovery/design steps during Request/Design, and extending it once Design/Plan defines concrete work). Finish these updates before the last `<script>` command of a reply: each one sets the state back to working, and `status` restores a wait for the user. Also run `take-over --agent '<your tool's name>'` after `start` and in a session that resumes a flow, and `check` before a commit.
- The `an-dr-agents` extension is the state file itself: its items show the workflow `flow` stages, build-iteration `progress`, next steps, approvals given, and the page, and its `sections` belong to `an-dr-ai-use-wip-data`.
- Warning that the progress file describes other work → tell the user and leave the file.

## Share and finish

- Before committing progress state, moving work to another machine, or running `finish`, read [references/finish.md](references/finish.md).
