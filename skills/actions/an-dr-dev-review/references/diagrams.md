# Diagrams in findings

A finding may carry one Mermaid diagram through `--diagram '<source>'` or `--diagram-path <file>`.

- Attach one when the problem is structural and a picture explains it faster than prose: a dependency pointing the wrong way, a request or handoff flow going wrong, a lifecycle with a missing transition, unclear ownership.
- Not for a line-level defect.
- Draw only what the code shows; diagram type and format follow `an-dr-convention-html-report`.
