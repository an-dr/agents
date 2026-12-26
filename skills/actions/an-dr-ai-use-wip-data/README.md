# an-dr-ai-use-wip-data

Keeps the data of the work in progress — what each skill needs between commands, sessions, or machines — in one file, `.transparent-agent/progress.an-dr-agents.json` in the repository, an extension of the [Transparent Agent](https://github.com/an-dr/transparent-agent) standard that any reader of it can show.

## When it runs

- A skill keeps state between commands, sessions, or machines.
- A skill reads another skill's state, within the fields the register allows.

## How it works

One script, `scripts/wip.py`, is the only way in. Its register, `scripts/sections.json`, gives each section one owner skill, the fields it may hold, and the fields each other skill may read. A write by any other skill, a field the register does not list, or a read beyond a reader's fields is refused, so every skill stays strict about what it uses.

## What you get

- `.transparent-agent/progress.an-dr-agents.json` — travels on a work branch in `DO-NOT-MERGE:` checkpoints while work is in progress; handover strips it from commits and keeps it local (untracked) for local integration.
- [an-dr-dev-integrate](../an-dr-dev-integrate/README.md) — reads the base branch and handover status (`phase`, `finishedAt`) from it and refuses to land a branch whose handover has not finished.
