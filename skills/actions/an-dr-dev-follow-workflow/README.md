# an-dr-dev-follow-workflow

The Vibe, Spec, and Supervised flows, written as data: `assets/flow.yaml` lists the steps of each flow, what you approve, and the instruction for every step. `transparent-agent` goes through that file and keeps the state in `.transparent-agent/progress.an-dr-agents.json`, so the step, approvals, and notes live in a file rather than in the agent's memory of the chat.

## When it runs

- You choose a flow for a task: **Vibe**, **Spec**, or **Supervised**.
- A repository already holds `.transparent-agent/progress.an-dr-agents.json`; the agent then reads the current step before every response, and shows it in the chat only when you ask.
- Work moves to another machine, or the plan's build iterations need reordering.

## How it works

Every flow walks the common path described in the [root README](../../../README.md#-how-the-flows-work): Request → Design → Plan → build iterations (Implement → Verify → Commit) → Approval → Handover. The agent gets the instruction of the current step only, and leaves the step by an exit it names: `go` once the step is done, or another such as `failed`. `scripts/checks.py` holds the conditions only Git can answer: the right branch, the committed iteration, the clean handover. A step whose approval or check is missing cannot be left, so the agent cannot skip an approval by forgetting it.

To change a flow, edit `assets/flow.yaml`; [its format](https://github.com/an-dr/transparent-agent/blob/main/plugins/transparent-agent/skills/transparent-agent/references/flows.md) is described in `transparent-agent`.

Whatever the agent cannot settle alone becomes a recorded question. It keeps exploring and brings the questions to you together.

## What you decide

| Flow       | You approve                                                       |
| ---------- | ----------------------------------------------------------------- |
| Vibe       | the result, by running it                                         |
| Spec       | the design, then the result                                       |
| Supervised | the scope, the design, the plan, each build iteration, the result |

You approve in your own words; the agent records them.

## What you get

- `.transparent-agent/progress.an-dr-agents.json` at the repository root — the state, including the base branch the work returns to and the handoff; committed with the work branch so another machine can resume it.
- `.transparent-agent/progress.json` — the live progress, with the concrete steps of the work and the current one; `python .transparent-agent/open-progress.py` shows it in a terminal. The official [Transparent Agent](https://github.com/an-dr/transparent-agent) skill leads all reporting and shows the steps of the flow with it. It is local and never enters git. Running work of others is never replaced, and finished work moves to `.transparent-agent/history/`.
- A draft pull or merge request, opened as soon as the work branch exists, so progress is visible on the platform from the start; handover cleans the branch and marks it ready. Without a remote, platform CLI, or login, the agent says what is missing and works without it.
- At the end, a handed-over branch and request ready to merge by anyone, even without agents: commits regrouped into their final state, work files stripped, every `DO-NOT-MERGE:` commit dropped, local state kept untracked on disk only, and readiness verified.

## Related skills

- [an-dr-dev-integrate](../an-dr-dev-integrate/README.md) — opens the draft request, and integrates the handed-over branch when you ask.
- [an-dr-git-modify-history](../an-dr-git-modify-history/README.md) — every commit and its automatic push.
- [an-dr-convention-branch-name](../../conventions/an-dr-convention-branch-name/README.md) — how the work branch is named.
