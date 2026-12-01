# Evaluation intent

Preserve these task-specific outcomes and regression boundaries:

- **BASE-001.** Adds an Unreleased section with Added and Fixed entries for the JSON output and the crash, each linked to its commit, and leaves out the test and dev-dependency commits.

The discovery cases reuse the first task with implicit and noisy phrasing so activation can be compared separately from execution. The negative case checks that a nearby request does not load the target or create unsolicited artifacts. Existing case IDs and their evidence remain stable.

Prefer the declared isolated environment. If only isolation controls are unavailable, use the testing convention's best-effort protocol and report security or discovery limits separately. ZIP fixtures contain complete baseline and working trees; commit the baseline before applying the working tree. Keep expected behavior and assertions private.
