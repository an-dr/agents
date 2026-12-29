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

Local runs answer one question, whether the last change broke something; CI runs everything.

- While building → only quick tests the last change could break.
- Verifying a finished part → the tests of the changed units, and those of a caller or dependent only when something it uses changed: an interface, a format, an output. A slow test, one that takes minutes, runs only when it covers the changed behaviour.
- Checking a whole branch, a release, or a change to something everything depends on (build configuration, dependency versions, shared test setup) → push it where that is allowed and read CI's result for that commit; no full run locally.
- After a failure → rerun the failed test, not its suite.
- A longer local run needs a reason, stated in the report: the user asked for it, CI does not cover the change (another OS, no job for it), it can lose data or affects security, or a CI failure must be reproduced.
- No CI, or it cannot run → offer the full local run as one `an-dr-ai-use-user-interface` confirmation.
- CI still running, failed, or unavailable is reported as that, never as passed. Say which tests ran locally and which are left to CI.

## Output

- Report how closely the local run matched CI and which CI checks it could not reproduce.
- Report failure cases, untested edges, documentation gaps, scope, and documentation consistency.
- Failures and gaps first, each with its `an-dr-ai-use-user-interface` finding level; passing suites as one count line.
- End with the next check or fix: what would resolve the first failure and what it needs.
- Name what the user can run to see the change.

## Rules

- Never weaken an assertion, skip a failing test, or treat an unrelated green suite as evidence.
- Investigate failures and return the change to implementation.
