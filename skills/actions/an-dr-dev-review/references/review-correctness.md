# Review: correctness

**Question:** does it break anything, here or elsewhere, or open a security hole?

## Method

1. For each changed condition, value, and return, look for an input, state, or order of events that gives a wrong result: empty, zero, negative, largest, missing, repeated, late, and cancelled.
2. Follow what the change promises its callers: open each caller, and check that it still holds.
3. Follow untrusted input to where it is used.

## Findings

- an input, state, or order of events for which the changed code gives a wrong result or fails;
- a caller the change made wrong, or an implementation that breaks its interface's contract;
- a security hole the change opens: untrusted input that reaches a command, query, path, or page; a missing permission check; a secret in code, logs, or messages;
- a swallowed error, or a failure that leaves data half changed;
- an answer or event that can arrive late and overwrite a newer one.
