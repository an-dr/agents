# Evaluation intent

Preserve these task-specific outcomes and regression boundaries:

- **WP-001.** Produces a self-contained HTML change-proposal artifact under `.tmp-ai-gen/change-proposal/`, pins `change-proposal-latest.html` via `an-dr-files-build-report`, separates observed repository facts from proposed behavior, leaves source files untouched, and reports the artifact path alongside the approval request.

The discovery cases reuse the first task with implicit and contextual phrasing so activation can be compared separately from execution. The negative case checks that a direct edit needing no approval does not load the target or create unsolicited artifacts. Existing case IDs and their evidence remain stable.

Prefer the declared isolated environment. If only isolation controls are unavailable, use the testing convention's best-effort protocol and report security or discovery limits separately. Keep expected behavior and assertions private.
