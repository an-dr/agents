# Share and finish

- `.transparent-agent/progress.an-dr-agents.json` is committable: commit it at each checkpoint in its own `DO-NOT-MERGE: <summary>` commit, never mixed with work, which the work branch's automatic push carries to the remote; never add it to an ignore file. A state in an older place, `.transparent-agent/extensions/an-dr-agents.json`, `tmp-agent-wip.json`, or `.progress/workflow.json`, is moved by the next command that changes it; commit the removal of the old file with it.
- Every path in `.transparent-agent/` and every path whose name starts with `tmp-` or `.tmp-` is a work file. It travels on the work branch until the handover strips it from the work commits.
- `finish` runs in `HANDOVER` after the result is approved, in every flow. It marks the state handed over and keeps it; committed as the branch's one `DO-NOT-MERGE:` commit, it names the base for `an-dr-dev-integrate` on any machine.
