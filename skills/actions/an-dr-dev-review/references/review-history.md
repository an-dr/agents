# Review: history

**Question:** is each commit of the branch one complete step?

**Read:** `an-dr-convention-commit`, and the output of `check-commits.py`.

Only for a whole branch. The other topics read the combined diff, where a commit that breaks the ones between, or hides a fix, does not show.

## Method

1. Read every subject and body in order, then `git show --stat` of each commit the script asks about, and its diff when the subject does not explain it.
2. For each small commit, name the commit it completes, or the purpose it has of its own.
3. Follow each symbol, file, and manifest entry that one commit adds, moves, or removes: its users have to change in the same commit or a later one that still builds.
4. Build each commit only when the user asks for it, in a separate clone. Otherwise say in the summary that the commits were not built.

## Findings

- a commit that does not build, or fails its tests, while the tip passes → `high`;
- a fix of released behaviour under a `docs`, `test`, or `refactor` subject;
- a fragment, naming the commit it belongs to;
- a commit with several purposes or over the maximum size, naming how to split it;
- a problem the script reports, or a message that does not say what the commit does.

Record one finding for each regrouping, on the main file of the commit, with its hash in the text. When several commits should be regrouped, give the proposal once in the summary: the commits now, what to join or split, and the result. Changing the history is a separate request.

## Not findings

- a small commit with its own purpose;
- a mechanical change over the maximum size whose message says so.
