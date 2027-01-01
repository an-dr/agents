---
name: an-dr-dev-follow-workflow
description: Run, resume, and enforce Vibe, Spec, or Supervised along the common path and each flow's approvals. Use when the user selects a flow, .transparent-agent/progress.an-dr-agents.json exists, the handoff needs rewriting, work moves to another machine, or build iterations change.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "6.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-ai-use-wip-data an-dr-concept-lab-notebook an-dr-convention-adr an-dr-convention-branch-name an-dr-convention-commit an-dr-dev-analyze-changes an-dr-dev-debug an-dr-dev-design an-dr-dev-implement-code an-dr-dev-implement-pipeline an-dr-dev-integrate an-dr-dev-review an-dr-dev-test an-dr-dev-write-documentation an-dr-dev-write-proposal an-dr-dev-write-readme an-dr-dev-write-specification an-dr-git-modify-history transparent-agent
---

# Workflow

Owns: the steps and approvals of every flow, in [assets/flow.yaml](assets/flow.yaml). `transparent-agent` goes through that file with its `flow` command, keeps the state, and prints one step at a time: what to do, what is missing, and where it leads. [scripts/checks.py](scripts/checks.py) holds the checks that need Git.

Below, `<flow>` stands for `python <transparent-agent>/scripts/transparent_agent.py flow <skill>/assets/flow.yaml`. Every command that writes also takes `--agent "<your tool's name>"`, left out here.

## Start or resume

1. Run `<flow>` first in every response while `.transparent-agent/progress.an-dr-agents.json` exists. Its output, not the file or the conversation, decides the step, the approvals, and the open questions. It is for you: do not repeat it in the chat unless the user asks for the status.
2. No unfinished flow → start as soon as the user chose one, on the branch the work returns to:

   ```sh
   python <transparent-agent>/scripts/transparent_agent.py start --no-section --task '<the work>'
   <flow> start --flow Vibe|Spec|Supervised
   ```

   `start` of the flow writes the route into the plan, so give no `--plan`.

   Then register the notebook, so that its reminders work:

   ```sh
   python <transparent-agent>/scripts/transparent_agent.py extension <skill>/assets/notebook.yaml show --agent "<your tool's name>"
   ```

   On another machine the state came with the branch: run the first line alone, then go on with `<flow>`.
3. A command fails → quote it and its error and stop; never reconstruct the state from the file. A state that does not fit is for the user to settle: repair it by hand, or `start --replace`; neither is ever done unasked.

## Work through it

```sh
<flow>                                # the current step, and all notes
<flow> go --result '<what you did>'   # to the next step
<flow> go failed                      # by another exit the step names
<flow> approve '<the user's words>'
<flow> note '<line>'
```

- Do what the printed step says, and nothing of a later step. Before `go`, run what its `Verify before go` line says, then report the outcome with `go --result '<what you produced, and how you verified it>'`. For the Approval step of Spec and Supervised, read [references/summary.md](references/summary.md).
- Keep the plan as [Plan](#plan) says.
- Take the exit of a step before any work of the next one: no edit while the flow is still at Branch.
- The user must decide → `wait` in the reply that asks, `update` after the answer, and `note` the answer. `go` is refused while the work waits.
- The chosen flow proves wrong → ask the user, then `<flow> start --flow <other> --replace`, only before anything is built. It begins at the first step and keeps the notes.

## Plan

The flow is the route: the order in which every task is done. The plan of `transparent-agent` is that route filled in for this task, so it is always longer and more exact than the flow. The user reads the plan to know what will happen.

- It starts as the route, with `[TBD: …]` for what is not known yet. Replace each `[TBD]` with real, small parts as soon as you learn them.
- A part says one thing that will be done, in words of this task: "Draw file name and mode in the status bar", not "Implement the change".
- `update --next` as soon as a part is done; `update --plan '<part>' '<part>' …` with all parts left when they change.

After the Request step of removing a library, the plan reads:

```text
1. [done]    Settle what is wanted, when it is done, and what is out of scope
2. [current] Choose what replaces the message bus
3. [next]    Choose how the session is saved
4. [next]    Cut the design into small parts
5. [next]    Create the work branch
6. [next]    [TBD: The change itself in small parts, once it is understood.]
7. [next]    Get your approval of the finished result
8. [next]    Hand over the clean branch
```

## Record

The notebook keeps what the work needs and shows it to the person. Its definition, [assets/notebook.yaml](assets/notebook.yaml), says what each field holds and in which steps it is due. The engine does not block a step on it, but after each step it lists what is still due, and the step it is in lists what to write there.

```sh
<notebook> set request "<the goal, in the user's words>"
<notebook> add decisions "<a choice, and why>"
<notebook> add results "<what was measured, and the command>"
<notebook> show
```

where `<notebook>` is `python <transparent-agent>/scripts/transparent_agent.py extension <skill>/assets/notebook.yaml`, with `--agent` on the writes. Write what is due before the next step: the reminder names it. Each entry is one line.

## Approvals

- [assets/flow.yaml](assets/flow.yaml) lists under `approve` which steps the user approves in each flow.
- Show what is being approved and `wait` in that same reply, then read the user's answer: one that plainly approves passes, one that asks for changes does not; when unsure, ask one `an-dr-ai-use-user-interface` confirmation.
- `approve` takes the user's own words, and counts for one visit of the step.

## Notes

Notes are what a new session has to go by. Begin each with its kind:

| Kind                                                     | When                                                                                                                 |
| -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `request:`, `goal:`, `constraint:`, `done when:`, `not:` | in the Request step                                                                                                  |
| `decision:`                                              | the user decided; what you chose yourself goes into `decide`                                                         |
| `hypothesis:`, `result:`, `dead end:`, `correction:`     | while building, by `an-dr-concept-lab-notebook`; a note is never edited                                              |
| `handoff:`                                               | at each commit, before a long-running step, and when the user stops: what is done, what comes next, and what is open |

## Share the state

- Before handover finishes, the state file may travel on the work branch in its own `DO-NOT-MERGE: <summary>` commit, never mixed with work, so another session or machine can resume. It is ignored by default: add it with `git add -f`.
- Every path in `.transparent-agent/`, and every path whose name starts with `tmp-` or `.tmp-`, is a work file. Handover strips them, and `go` refuses while one is left. The state stays on disk, untracked, for `an-dr-dev-integrate`.
- The work returns to another base → `git config branch.<work>.an-dr-base <branch>`, and retarget the request.
