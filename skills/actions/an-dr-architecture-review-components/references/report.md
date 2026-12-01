# Analysis report

Format: `an-dr-convention-html-report`, which decides how levels look.

## Levels

| Finding                                            | Level      |
| -------------------------------------------------- | ---------- |
| Cycle through stable components                    | `critical` |
| Cycle among task components                        | `high`     |
| Arrow against stability, or CCP break              | `high`     |
| Component in the Zone of Pain, or CRP or REP break | `medium`   |
| Needless or misplaced arrow                        | `notice`   |
| Component in the Zone of Uselessness               | `notice`   |
| Genuine arrow                                      | `ok`       |

## Contents, in order

1. Scope and provenance: what was mapped, how, what was excluded.
2. Starting numbers and a one-paragraph conclusion.
3. Current graph as a diagram, cycle arrows marked.
4. Metrics table per component: Fan-in, Fan-out, I, A, D, zone; and a scatter of A against I with the main sequence.
5. Findings table sorted by level: ID, Level, Arrow or component, Problem, Bucket or principle, Proposed move. IDs are stable and unique; link an ID to its detail section when evidence or the move needs room.
6. Details keyed by ID: where the arrow or component comes from, why it is a problem, the exact edit proposed, the principle a merge or split trades away, what it must preserve.
7. Proposed graph as a diagram and projected numbers, so the reader sees the whole result before approving any part.
8. New components with what each owns; what was left alone and why; open questions.
