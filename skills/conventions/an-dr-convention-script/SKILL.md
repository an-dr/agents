---
name: an-dr-convention-script
description: Rules for scripts a skill ships — non-interactive execution, tests under scripts/tests, a local test runner, and portable dependencies. Use when writing, changing, or reviewing any script under a skill.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.6.0"
  an-dr.type: convention
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-convention-agent-skill-testing
---

# Convention: script

Defers: `scripts/tests/`, fixtures, local test runners, and free checks versus agent evaluations to `an-dr-convention-agent-skill-testing`; output form to `an-dr-ai-use-user-interface`.

## Rules

- A script exists only for repeated, mechanical work; `SKILL.md` says when it runs.
- Scripts use Python 3 and the standard library, run non-interactively, and exit non-zero on failure.
- A skill's script tests run after every change to the skill, its scripts, or its tests, against the final edited scripts; a pre-edit pass verifies nothing.
- Missing tests or failed assertions are reported, never claimed as success.
- Script tests need no model calls or separate approval; paid behavioral evaluations need an explicit user request.
- Output is printed for the user in `an-dr-ai-use-user-interface`'s safe Markdown (pipe tables, short status lines, a report path), progress noise off stdout, so it is relayed without reshaping; `SKILL.md` says what it shows and that it is relayed.
- A script that prints text it did not write, or any non-ASCII character, sets stdout and stderr to UTF-8 first, and one that reads another program's text names the encoding: on Windows a pipe defaults to a legacy code page.
- User-facing stdout sits between `<!-- user-output: verbatim -->` or `<!-- user-output: summarize -->` and `<!-- /user-output -->`, each marker on its own line, emitted with plain `Write-Output`, no shared helper.
- `verbatim`: read exactly as printed, such as a status table. `summarize`: condensed by the agent, such as findings or a long list. Outside the markers: detail the agent may omit.
- Own files are reached through `Path(__file__).resolve()`; never an absolute path, a repository-layout path such as `skills/<name>`, or a submodule folder name.
- Another skill is reached only through its public script, in a folder passed as a mandatory parameter named after the skill (`-<Name>Skill`); `SKILL.md` passes `<that-skill-name>`. Skills need not be installed side by side, so no `$PSScriptRoot/../..`, registry, or fixed path.
- The script checks the public script exists in that folder and throws naming the parameter when not.
- Another skill's internal module is never imported; a caller needing more extends that public script's parameters.
- A few generic functions two skills need are copied into each, owned by that skill and marked as a copy; sharing is not worth the coupling.
- Everything a script runs lives in its skill's folder; no shared code folder at the root or elsewhere, which would break a skill installed or published alone.

## Check

`scripts/check-scripts.py` checks Python syntax, nonportable dependencies, missing test runners, script tests left in production folders, and any PowerShell script left under a skill. It exits non-zero on any problem.
