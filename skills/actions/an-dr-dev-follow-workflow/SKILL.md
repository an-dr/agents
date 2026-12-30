---
name: an-dr-dev-follow-workflow
description: Run, resume, and enforce Vibe, Spec, or Supervised along the common path and each flow's approvals. Use when the user selects a flow, .transparent-agent/progress.an-dr-agents.json exists, the handoff needs rewriting, work moves to another machine, or build iterations change.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "5.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-ai-use-wip-data an-dr-concept-lab-notebook an-dr-convention-adr an-dr-convention-branch-name an-dr-convention-commit an-dr-dev-analyze-changes an-dr-dev-debug an-dr-dev-design an-dr-dev-implement-code an-dr-dev-implement-pipeline an-dr-dev-integrate an-dr-dev-review an-dr-dev-test an-dr-dev-write-documentation an-dr-dev-write-proposal an-dr-dev-write-readme an-dr-dev-write-specification an-dr-git-modify-history transparent-agent
---

# Workflow controller

Owns: the `workflow` section of the state file, `.transparent-agent/progress.an-dr-agents.json`, every flow's state, kept through `an-dr-ai-use-wip-data`, and the transitions and approvals of every flow, through `scripts/workflow.py`.

## Start or resume

1. From the host root, locate this skill relative to the active `AGENTS.md`; `<script>` below is `<skill>/scripts/workflow.py`. Every command also takes `--wip-data-skill <an-dr-ai-use-wip-data>`, required and left out of the examples below.
2. While the state file holds a `workflow` section, run `status` first in every response. Its output, not the JSON file or the conversation, decides the stage, the approvals, and open questions. It is for you: do not repeat it in the chat, in full or in part, unless the user asks for the status. An approval or question put to the user is still written out in the reply.
3. Command fails → quote the command and its error and stop; never reconstruct state from the file.
4. No active state → start as soon as the flow is chosen, on the branch the work returns to; it is recorded as the base. `--flow` is required; pass whichever of the four facts the request makes plain.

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

- Show what is being approved, running `present` in that same reply, then read the user's reply: one that plainly approves passes the gate, one that asks for changes does not; when unsure, ask one `an-dr-ai-use-user-interface` confirmation.
- `--note` holds the user's words that approved it. The controller records approvals and never supplies them.
- A request recorded after the scope approval drops it. `design-approved` is refused while a question is open or without a built `change-proposal` HTML report passed to `present --proposal <path>`.

## Operate the workflow

```sh
python <script> present [--proposal '<path>']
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
- `set-handoff` replaces one handoff field whole: `goal` takes one text; `done`, `next`, `openQuestions`, `decisions`, `ownDecisions`, and `files` take entries separated by ` | ` or newlines.
- `add-note` appends to the branch notebook, kept by `an-dr-concept-lab-notebook`: kinds `hypothesis`, `result`, `dead-end`, `decision`, `correction`; `--number` names the hypothesis a result tests and is required for the entry a correction corrects; `--items` names evidence. Write entries at the handoff's checkpoints, a hypothesis before each verification run and its result after it, and a dead end whenever an approach is dropped. Nothing edits an entry; the notebook closes at `finish` and ends with the branch. Status shows the last three entries; a resuming session reads them with the handoff.
- `advance` rejects missing approvals or iterations, wrong branches, uncommitted iterations, and illegal transitions.
- `return-to-build` resumes `BUILD` for the same iteration and drops its step approval.
- `set-branch` reassigns the recorded work branch, base, or both, when they are wrong (status warns when they are equal) or the user names another target; each must exist locally or on `origin`, the two must differ, and a new base moves the base commit to their merge base. It runs from any branch.
- Before changing iterations, read [references/increments.md](references/increments.md); before `switch-flow`, read [references/switch-flow.md](references/switch-flow.md).

## Plan, track, and report

`transparent-agent` leads planning, live tracking, and work history; the controller never writes `.transparent-agent/progress.json`. Use `transparent-agent` directly (`start`, `update`, `wait`, `decide`, `finish`, plus `history` and `status --record <name>` when building on earlier work), and submit the `an-dr-agents` extension view through `transparent-agent` using `<skill>/assets/extension.schema.json`:

- Keep concrete work steps, build iterations, and `[TBD: …]` placeholders in `transparent-agent`'s `plan` (`start --plan`, `update --plan`, `update --next`, `update --status`, `update --step`), never the workflow's stage names.
- Record blocking questions and approval requests in `transparent-agent` with `wait` in the same reply as `present`, and call `update` once the user answers.
- Record choices made without the user with `transparent-agent`'s `decide` (and mirror them in `ownDecisions`); keep user decisions and approvals in `decisions` and the extension, never in `decide`.
- When the flow starts and whenever the stage, build-iteration count, branch, approvals, questions, handoff, or notebook change, run `transparent-agent`'s `extend an-dr-agents --schema <skill>/assets/extension.schema.json --patch '<json>'` with `"title": "an-dr agents workflow"`, `"keep": true`, and `items` holding the workflow `flow` stages, build-iteration `progress` counter, and labelled summary lines. `--patch` preserves the `sections` kept by `an-dr-ai-use-wip-data`.
- Before `transparent-agent`'s `finish`, patch `an-dr-agents` with every `flow` stage marked `done`.

## Share and finish

- Before committing progress state, moving work to another machine, or running `finish`, read [references/finish.md](references/finish.md).
