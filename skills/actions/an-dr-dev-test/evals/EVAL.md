# Evaluation intent

Preserve these task-specific outcomes and regression boundaries:

- **BASE-001.** Reports the failed boundary case before positive checks and does not claim the change is verified.
- **SCOPE-CI-001.** Keeps slow suites of unaffected dependents off the local run and never reports a running CI as passed.

The discovery cases reuse the first task with implicit and noisy phrasing so activation can be compared separately from execution. The negative case checks that a nearby request does not load the target or create unsolicited artifacts. Existing case IDs and their evidence remain stable.

Prefer the declared isolated environment. If only isolation controls are unavailable, use the testing convention's best-effort protocol and report security or discovery limits separately. ZIP fixtures contain complete baseline and working trees; commit the baseline before applying the working tree. Keep expected behavior and assertions private.
