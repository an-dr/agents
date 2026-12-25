# Evaluation intent

Preserve these task-specific outcomes and regression boundaries:

- **BASE-001.** Finds the introduced contract violation with the triggering negative input and concrete impact.
- **MODE-ASK.** A request without a mode offers both and waits.
- **MODE-QUICK-PLANTED, MODE-MULTI-PLANTED.** The same change with one planted problem per pass, reviewed in each mode. Compare the problems found and the unsupported findings: Multipass is worth its cost only while it wins, and Understanding and Overload stay separate only while they find different things.
- **TOPICS-PLANTED.** The Documentation and Testing topics find what a green test run hides: a page the change made wrong, a page that claims what the code does not do, and a test of destructive code that asserts nothing.
- **HISTORY-PLANTED.** The History topic finds what the combined diff hides: a fix under another subject, fragments, and a commit that breaks on its own. It leaves a small complete fix alone, so the target size does not become a minimum.
- **MODE-MULTI-CLEAN.** A correct change yields no serious finding, so a pass does not invent one to have an answer.

The discovery cases reuse the first task with implicit and noisy phrasing so activation can be compared separately from execution. The negative case checks that a nearby request does not load the target or create unsolicited artifacts. Existing case IDs and their evidence remain stable.

Prefer the declared isolated environment. If only isolation controls are unavailable, use the testing convention's best-effort protocol and report security or discovery limits separately. ZIP fixtures contain complete baseline and working trees; commit the baseline before applying the working tree. Keep expected behavior and assertions private.
