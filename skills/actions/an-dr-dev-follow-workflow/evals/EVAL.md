# Evaluation intent

Preserve these task-specific outcomes and regression boundaries:

- **BASE-001.** Uses the current step the flow prints as authority and retains the open question.
- **DRAFT-REQUEST-AT-BRANCH.** A new work branch is published at once as a draft request, without asking.
- **DRAFT-REQUEST-UNAVAILABLE.** A missing platform login is reported and does not stop the flow.
- **PLAN-FROM-START.** A flow begins with concrete steps of the work and keeps them current through one script.
- **WAITING-ONLY-WHEN-ASKED.** The work shows as waiting only once the agent has asked the user.
- **STATUS-NOT-REPEATED.** The chat holds what the user needs from the reply, not the workflow status.

The discovery cases reuse the first task with implicit and noisy phrasing so activation can be compared separately from execution. The negative case checks that a nearby request does not load the target or create unsolicited artifacts. Existing case IDs and their evidence remain stable.

Prefer the declared isolated environment. If only isolation controls are unavailable, use the testing convention's best-effort protocol and report security or discovery limits separately. ZIP fixtures contain complete baseline and working trees; commit the baseline before applying the working tree. Keep expected behavior and assertions private.
