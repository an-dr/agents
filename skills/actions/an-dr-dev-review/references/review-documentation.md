# Review: documentation

**Question:** is the documentation still true, and enough for a newcomer?

**Skip when** the change alters no behaviour, interface, setting, structure, or documentation.

**Read:** `an-dr-convention-documentation` for what belongs where and how much is enough, and the documentation check output. A repository that arranges its documentation another way is judged by its own arrangement.

## Method

1. List what the change does differently for a user, a caller, or a developer.
2. Find each statement about it, in `docs/`, READMEs, and doc comments: search for the names, paths, defaults, and messages the diff touches, before and after.
3. Check every concrete claim in the changed pages against the code: paths, names, defaults, steps, limits.
4. For each page the change renames, retitles, moves, or removes, and each ID it drops, search the whole repository, code included, for the old title, ID, and path.
5. Answer the newcomer questions for the changed part from the documentation alone.

## Findings

- a statement the change made wrong, or a changed page that contradicts the code → `high`;
- a changed behaviour, interface, setting, or main flow whose page does not say so;
- a newcomer question about the changed part that only the code answers;
- a new part that structure, runtime, or design pages should name and do not;
- a reference to a page or ID that the change left pointing at nothing or at something else → `high`;
- a path or file name of a documentation page added to code, where `an-dr-convention-code` allows only a title or an ID;
- an ADR superseded in part, or archived without its successor or reason;
- a missing ADR for a new public contract or ADR exception;
- a fact stated in two places, or a plan described as if it existed;
- a finding of the documentation check on a page the change adds, moves, or links.

## Not findings

- Wording and style preferences.
- What one function or file already shows.
- Older gaps the change does not touch: name them in the summary as existing documentation debt.
