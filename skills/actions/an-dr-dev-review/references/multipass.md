# Multipass review

Reviewers each answer one topic's question about the same diff; the main agent verifies and merges what they return.

## Passes

One pass per topic of the table in `SKILL.md`. Skip a pass whose question the diff cannot raise; name it and the reason in the summary.

## Run

1. Hand the layout, documentation, weakening, and commit check outputs to the passes whose files name them.
2. Start one fresh-context subagent per pass, in parallel where the host allows. Give it the repository path, the diff command, its topic file, and the Judge rules of `SKILL.md`; never the conversation, the author's reasoning, or another pass's findings.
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
