---
name: an-dr-ai-use-wip-data
description: Store and read the data of the current operation in the state file .transparent-agent/progress.an-dr-agents.json, through one script and a strict register of sections, owners, fields, and readers. Use whenever a skill keeps state between commands, sessions, or machines, or reads another skill's state.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "2.1.0"
  an-dr.type: action
  an-dr.dependencies: none
---

# WIP data

Owns: `.transparent-agent/progress.an-dr-agents.json` at the repository root and its register, `scripts/sections.json`. No skill reads or writes the file except through `scripts/wip.py`.

## Read and write

```sh
python <skill>/scripts/wip.py get --section <section> --reader <reading-skill> --field <field>
python <skill>/scripts/wip.py get --section <section> --reader <owning-skill>
python <skill>/scripts/wip.py set --section <section> --owner <owning-skill> --json-path <file>
python <skill>/scripts/wip.py remove --section <section> --owner <owning-skill>
python <skill>/scripts/wip.py path
```

- `get` prints compact JSON, `null` when the section or field is absent. The owner may read the whole section; any other reader names one field it is registered for.
- `set` replaces the whole section with the JSON in `--json-path`; only the owner may, and only with registered fields. `remove` deletes the section and the file once it is empty.
- A script calling another skill's script passes this skill's folder as its WIP data skill parameter, and calls `wip.py` in its own process.

## Register a section

- Add the section to `scripts/sections.json` with its `owner`, every field it holds, and per reader skill the fields that skill may read; extend the tests in `scripts/tests/test-wip.py` in the same change.
- One owner per section, named after the skill that writes it; a second writer is a design error, solved by a field the owner writes for it.

## The file

- An extension of the [Transparent Agent](https://github.com/an-dr/transparent-agent) standard: `{ "title", "keep": true, "schemaVersion": 1, "sections": { "<section>": { … } } }`, written atomically. Any other field, such as the `items` the standard's own script writes, stays.
- The state of a running workflow is the `flow` field, which only the `flow` command of the standard's own script writes. `get` reads it as the `workflow` section, by the paths the register gives under `flow`; `set` and `remove` refuse that section while the field exists.
- A file in its older place, `tmp-agent-wip.json`, is read there and moved by the next `set`.
- It is a work file, so before handover finishes it travels on a work branch in `DO-NOT-MERGE:` checkpoint commits for another machine to resume, and never lands: handover strips it from every commit and keeps it local (untracked) for local integration.
