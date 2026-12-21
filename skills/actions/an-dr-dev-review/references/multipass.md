# Multipass review

Six reviewers each answer one question about the same diff; the main agent verifies and merges what they return.

## Passes

| Pass                | Question                                                   | Reads                                                                                                                        |
| ------------------- | ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Correctness         | Does it break, or open a security hole?                    | —                                                                                                                            |
| Completeness        | What did the change leave wrong or unprotected?            | output of `check-weakening.py`                                                                                               |
| Structure           | Is each part in the right place and shape?                 | `an-dr-concept-clean-dependencies`, `an-dr-concept-clean-components`, `an-dr-concept-coding-principles`, layout check output |
| Conventions         | Does it follow this repository's rules and current idioms? | host instructions, `an-dr-convention-code`, `an-dr-convention-commit`                                                        |
| Human Understanding | Is what a reader needs there, and clear?                   | Ergonomics in [checklist.md](checklist.md)                                                                                   |
| Context Overflow    | Must a reader take in more than the task needs?            | `an-dr-concept-ai-slop`, Cost to the next reader in [checklist.md](checklist.md)                                             |

- Structure also reads Architecture and reviewability in [checklist.md](checklist.md).
- Completeness covers callers, tests, documentation, and names the change made wrong.
- Skip a pass whose question the diff cannot raise, such as Structure for a prose-only change; name it and the reason in the summary.

## Method of the reader passes

Human Understanding finds too little:

1. Explain what the change does and why, from the repository alone.
2. Report each place that needed a guess or that the code contradicts: misleading name, hidden side effect, missing reason, unexplained exception, hollow prose, reference only a conversation resolves.

Context Overflow finds too much, for a person and for an agent loading the files:

1. Trace each main behaviour the diff changes; list the files to open and the facts to remember.
2. Report what the reader carries without need: behaviour scattered over files or flags, a unit mixing concerns, indirection with no boundary, slop, an instruction file loading detail only one task uses.
3. Apply the cut test of `an-dr-concept-ai-slop` to each added item.

Both name the line, what the reader must know or would get wrong, and the fix. Complexity the problem itself requires is not a finding; no numeric limit makes one.

## Run

1. Hand the layout and weakening check outputs to the passes that read them.
2. Start one fresh-context subagent per pass, in parallel where the host allows. Give it the repository path, the diff command, its table row with the files that row names, its method, and the Judge rules of `SKILL.md`; never the conversation, the author's reasoning, or another pass's findings.
3. Instruct it to change no file, write no review record, and return findings only, each with file, line, evidence, cost, and recommendation. "No findings" is a complete answer.
4. No subagents in the host → run the passes one after another, finishing each before the next, and state in the summary that they shared one context.
5. A pass that failed or returned nothing usable → rerun it once, then report it in the summary as not covered.

## Merge

1. Open the cited code for each finding; drop one the code does not support or the change did not cause.
2. Join findings with one cause into one, keeping the strongest evidence and the most serious effect.
3. Settle opposite advice, such as add a comment against cut it, into one recommendation: prefer a clearer name or structure that needs neither.
4. Set severity across the whole set, not per pass, with the levels `SKILL.md` fixes for layout, weakening, and slop.
5. Record the result with `review-note.py`; only the main agent writes the record. Slop goes to the `slop` section whichever pass found it.
6. State in the summary the mode, the passes run, and the passes skipped or not covered.
