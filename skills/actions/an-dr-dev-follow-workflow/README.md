# an-dr-dev-follow-workflow

The workflow controller: it keeps every flow's state in one file, `.transparent-agent/progress.an-dr-agents.json`, and enforces the common path and each flow's approvals, so the stage, approvals, questions, build iterations, and the handoff live in a file rather than in the agent's memory of the chat.

## When it runs

- You choose a flow for a task: **Vibe**, **Spec**, or **Supervised**.
- A repository already holds `.transparent-agent/progress.an-dr-agents.json`; the agent then checks the controller's status before every response, and shows it in the chat only when you ask.
- Work moves to another machine, or the plan's build iterations need reordering.

## How it works

Every flow walks the common path described in the [root README](../../../README.md#-how-the-flows-work): Request → Design → Plan → build iterations (Implement → Verify → Commit) → Approval → Handover. The controller is one script, `scripts/workflow.py`. Each command reads the state, checks that the transition is legal — approval present, right branch, iteration committed, no open question before the design is approved, planning finished before building — writes the new state, and refuses anything else, so the agent cannot skip an approval by forgetting it.

Whatever the agent cannot settle alone becomes a recorded question. It keeps exploring and brings the questions to you together.

## What you decide

| Flow       | You approve                                                       |
| ---------- | ----------------------------------------------------------------- |
| Vibe       | the result, by running it                                         |
| Spec       | the design, then the result                                       |
| Supervised | the scope, the design, the plan, each build iteration, the result |

You approve in your own words; the agent records them with the controller.

## What you get

- `.transparent-agent/progress.an-dr-agents.json` at the repository root — the state, including the base branch the work returns to and the handoff; committed with the work branch so another machine can resume it.
- `.transparent-agent/progress.json` — the live progress, with the concrete steps of the work and the current one; `python .transparent-agent/open-progress.py` shows it in a terminal. It is written by the official [Transparent Agent](https://github.com/an-dr/transparent-agent) skill, which is installed with this one. The controller writes the plan: the steps the agent names, every build iteration, and the flow's mandatory steps up to the final approval and the handover, so the plan is never all done before the flow is. Work that is not decided yet shows as `[TBD: <expected content in one sentence>]`. It also puts the stages, build-iteration progress, the branch, questions with their answers, the handoff, your decisions and approvals, and the latest notebook entries and steps into the `an-dr-agents` extension (`progress.an-dr-agents.json`). It says that the work waits for you only once the agent has asked you something. It is local and never enters git, and a file that other work left there is never overwritten.
- A draft pull or merge request, opened as soon as the work branch exists, so progress is visible on the platform from the start; handover cleans the branch and marks it ready. Without a remote, platform CLI, or login, the agent says what is missing and works without it.
- At the end, a handed-over branch and request ready to merge by anyone, even without agents: commits regrouped into their final state, work files stripped, every `DO-NOT-MERGE:` commit dropped, local state kept untracked on disk only, and readiness verified.

## Related skills

- [an-dr-dev-integrate](../an-dr-dev-integrate/README.md) — opens the draft request, and integrates the handed-over branch when you ask.
- [an-dr-git-modify-history](../an-dr-git-modify-history/README.md) — every commit and its automatic push.
- [an-dr-convention-branch-name](../../conventions/an-dr-convention-branch-name/README.md) — how the work branch is named.
