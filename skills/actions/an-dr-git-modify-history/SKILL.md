---
name: an-dr-git-modify-history
description: Change a repository's local history — record commits in the repository's own message style, else Conventional Commits, regroup unpushed commits into coherent ones, and rewrite non-conforming messages. Use whenever work is ready to commit, and before any push or integration of unpushed commits.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "3.1.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-convention-commit
---

# Modify history

Defers: the message format and its checker to `an-dr-convention-commit`.

## When to use which section

| Situation                                              | Section                               |
| ------------------------------------------------------ | ------------------------------------- |
| Work is ready to commit                                | Regroup unpushed commits, then Commit |
| Commits must name the request they belong to           | Add a reference                       |
| About to push, or to hand a branch to integration      | Regroup unpushed commits              |
| Commits on an unpushed branch break the message format | Rewrite messages                      |
| One message to check                                   | Check an existing message             |
| A branch is handed over and must carry no work files   | Strip tmp files                       |

## Regroup unpushed commits

Unpushed commits are `git log --oneline @{u}..HEAD`; without an upstream, the merge base with the default branch to `HEAD`. On a work branch, which is pushed automatically, every commit after the merge base with the base branch counts as unpushed, and a regroup is pushed with `--force-with-lease`. Evaluate them every time before committing and before pushing, and regroup with `git reset --soft`, `git commit --fixup` plus `git rebase --autosquash`, or a non-interactive rebase:

- Fold a fix, a follow-up, or a "WIP" into the commit it corrects.
- Fold every `DO-NOT-MERGE:` commit into one at the tip, holding only what must not land; work never shares a commit with it.
- Drop add-then-remove pairs: a change and its revert, or a line added and later deleted, leave no trace in history.
- List the commits with `python <skill>/scripts/check-commits.py --base <base>`; clear every problem and answer every question it prints.
- For each commit it calls small, join a fragment to the commit it completes and name it as a Changes entry; keep a commit with its own purpose. `an-dr-convention-commit` defines both.
- Keep unrelated concerns apart; a formatting-only change and a mechanical rename stay their own commits.
- Every regrouped commit stays within `an-dr-convention-commit`: never merge past its commit limit, and split a commit over it.
- Compare the tree before and after: a regroup changes no file. Then build every commit whose own tree is new, and run the tests of every joined one, in a separate clone; a moved commit can break the ones between. Fix a break by moving the lines it needs, never by a commit on top.
- Never rewrite a commit pushed to any other branch. Each regrouped commit's message goes through Commit's checker.

## Commit

1. Review the staged diff; split it if it carries more than one concern.
1. Read the last 30 subjects on the default branch. When they show a clear style other than the convention's, write the message in that style, keeping the convention's attribution rules, commit with `python <skill>/scripts/new-commit-is-allowed.py && git commit`, and skip the rest of this list.
1. Delegate drafting to a subagent on a mid-tier model. For the spawn and its inputs, read [references/drafting.md](references/drafting.md).
1. Check and record the returned draft in one call:

```sh
python <skill>/scripts/new-commit.py \
    --type fix --scope ci \
    --commit-message-skill <an-dr-convention-commit> \
    --summary 'comma-separate cargo install --features on win-arm64' \
    'cargo took only env_logger from --features, making structopt a package' \
    'shell:true joins argv with unquoted spaces, splitting the value in two'
```

- `--problem` is prose; the script puts each paragraph on one line. Trailing arguments are Changes entries and each `--trade-off` is one Trade-offs entry: one quoted string each, without the `- ` marker. All are optional.
- The script assembles the subject and the labelled sections, appends the lines of `--footer` (for example `--footer 'Refs: #44'`) after a blank line, and commits only when the checker passes; otherwise it prints violations and commits nothing.
- `new-commit-is-allowed.py`, which `new-commit.py` runs itself, refuses the commit while the work reported in `.transparent-agent/progress.json` was last updated more than 15 minutes ago. Report the real state as its output says, then commit again; never get past it with a plain `git commit`. Fixups and rebases of a regroup need no check.
- On a work branch, push after every commit (`git push -u origin HEAD` the first time); never push the base branch from here.
- `--breaking` adds `!` and requires a `BREAKING-CHANGE:` footer; `--dry-run` prints the message; `--amend` rewrites the tip.

## Rewrite messages

Run only before a first release or on an unpushed branch; rewriting published history forces every other clone to recover by hand. Regroup first, then rewrite the result's messages.

1. Find what breaks the format; changes nothing:

```sh
python <skill>/scripts/check-history.py --commit-message-skill <an-dr-convention-commit> [--range <rev>] [--from-root] [--failing-only]
```

Default range: merge base with the default branch to `HEAD`; refuses to guess a range while the default branch is checked out.

2. For each failing commit, read what it did (`git show --stat <sha>`, the diff when the subject is unclear) and write the replacement to `<directory>/<sha>.txt`. Short hashes work; commits without a file keep their message; the directory is outside the repository, since rewriting requires a clean working tree.
3. Apply the replacements:

```sh
python <skill>/scripts/rewrite-messages.py --message-directory <directory> --commit-message-skill <an-dr-convention-commit> [--range <rev>] [--from-root]
```

Validates every replacement before writing any commit, so a violation aborts with history untouched. Records a backup ref under `refs/backup/an-dr-git-modify-history/`, preserves author and committer identity and dates, and aborts when the rewritten tip's tree differs from the old one.

4. Re-run step 1; it must report zero commits needing rewriting.

## Add a reference

```sh
python <skill>/scripts/add-reference.py --reference '#44' --range <base> --commit-message-skill <an-dr-convention-commit>
```

Puts the reference first in the `Refs:` footer of every commit after the merge base with `<base>`, through `rewrite-messages.py` and its checks. Commits that already lead with it are left alone; when all do, nothing changes. A commit that breaks the format stops it: rewrite that message first. Skip it where the host's own message style applies.

## Strip tmp files

```sh
python <skill>/scripts/strip-tmp-files.py --base <base>
```

Rewrites every commit after the merge base with `<base>` without paths whose name starts with `tmp-` or `.tmp-` and without `.transparent-agent/`, drops commits that held nothing else, and keeps authors, dates, and messages. The files stay on disk, untracked. It needs linear history and a working tree clean apart from these files.

## Check an existing message

```sh
python <an-dr-convention-commit>/scripts/check-message.py --path <file>
python <an-dr-convention-commit>/scripts/check-message.py --commit HEAD
```

Exits non-zero on a violation and prints length warnings; relay both to the user.

## Rules

- Committing never authorizes pushing.
- After a rewrite the branch diverges from its remote; `git push --force-with-lease` is the user's decision, never automatic.
