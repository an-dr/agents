---
name: an-dr-dev-test
description: Verify a code change. Use for relevant tests, boundary and failure cases, regression coverage, and reporting what testing can and cannot establish.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.3.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-dev-implement-adversarial-ut
---

# Testing

Defers: systematic bug hunts to `an-dr-dev-implement-adversarial-ut`, finding levels to `an-dr-ai-use-user-interface`.

## Select the tests

1. Take test commands and locations from the host `README.md` and project instructions.
2. Test changed executable or compilable behaviour. Comment, doc-comment, or Markdown-only change → no suite; verify claims and links through the relevant writing skill.
3. Cover happy path, boundary values, failure cases, and no-op safety for changed public interfaces.
4. Bug fix → reproduce the failure with a test first; keep it as the regression anchor.

### Critical behaviours

Always tested, whatever the size of the change:

- what can lose, overwrite, or corrupt data, or cannot be undone;
- security: permissions, secrets, and untrusted input;
- formats, commands, and interfaces other programs rely on;
- order and timing: late, repeated, or cancelled events;
- what the user is left with when a step fails.

A coverage report finds code no test runs; a percentage proves nothing and is no goal unless the project sets one.

## Match CI

Local green should predict CI green.

1. Read the CI configuration and list what it checks for the changed area: commands and flags, linters, formatters, type checks, warnings as errors, coverage thresholds, tool and runtime versions, OS matrix, environment.
2. Run those checks locally with CI's commands, flags, and versions, through the entry point CI calls when there is one, narrowed to the scope below; report what the narrowing left to CI.
3. A check that cannot run locally (another OS, secrets, hardware, services) → nearest substitute (container, mock, dry run); otherwise report it as a gap left to CI.
4. Local setup and CI diverge (different commands, flags, versions, or a check only CI runs) → report it as a finding; aligning them is proposed follow-up work, not a silent change.

## Choose the scope

- Local runs → only affected tests: changed units, their callers, dependent components; a check of a whole branch covers everything it touched.
- Full suite locally → only when the user asks for it in their own words.
- Before a release, or a change to something everything depends on (build configuration, dependency versions, shared test setup) → still affected tests only; advise a full run and offer it as one `an-dr-ai-use-user-interface` confirmation.
- Say which tests ran locally and which are left to CI.

## Output

- Report how closely the local run matched CI and which CI checks it could not reproduce.
- Report failure cases, untested edges, documentation gaps, scope, and documentation consistency.
- Failures and gaps first, each with its `an-dr-ai-use-user-interface` finding level; passing suites as one count line.
- End with the next check or fix: what would resolve the first failure and what it needs.
- Name what the user can run to see the change.

## Rules

- Never weaken an assertion, skip a failing test, or treat an unrelated green suite as evidence.
- Investigate failures and return the change to implementation.
