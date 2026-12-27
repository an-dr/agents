---
name: an-dr-dev-write-changelog
description: Write or update CHANGELOG.md from the commits since the latest release tag - entries in the Unreleased section as work lands, the version's entry at a release - in the Common Changelog format. Use when changes should be recorded in a changelog, before a release or pre-release, or when the user asks to update or fix a changelog.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: action
  an-dr.dependencies: an-dr-ai-use-user-interface an-dr-convention-common-changelog
---

# Write the changelog

Defers: the format, what is left out, and the checker to `an-dr-convention-common-changelog`.

## Collect

1. Find the latest release tag: the newest semantic version tag without a pre-release suffix; none → every commit counts.
2. List the commits since it: `git log --no-merges --format='%h %s' <tag>..HEAD`; read the diff of any commit whose subject does not say what a user notices.
3. Read what `CHANGELOG.md` already records for them, by commit hash in its references; a commit already referenced is not added twice.
4. No `CHANGELOG.md` → create it with `# Changelog`; past releases are not reconstructed unless the user asks.

## Write

- Drop what the convention leaves out; fold commits that make one user-visible change into one entry with each commit as a reference.
- Write each entry from what a user notices, in the convention's group and order; a breaking commit (`!`, `BREAKING-CHANGE:`, or `BREAKING CHANGE:`) becomes a `**Breaking:**` entry.
- Take the commit link base from the `origin` remote; no remote → ask for it.

| Occasion                  | Target                                                                                                                      |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Work lands, or on request | `## [Unreleased]`, created when missing, with its comparison link from the latest release tag                               |
| Pre-release               | `## [Unreleased]`, completed; a pre-release publishes it as its notes                                                       |
| Release `<version>`       | Unreleased renamed `## [<version>] - <today>`, its link pointing at the release tag; no new Unreleased until changes follow |

## Check

```sh
python <an-dr-convention-common-changelog>/scripts/check-changelog.py --path CHANGELOG.md
```

Fix every reported problem and run it again until it passes.

## Output

Through `an-dr-ai-use-user-interface`: the target section, entries added, commits left out and why, and the checker result.

## Rules

- Never edit a released version's entry, except to fix a broken link or a factual error the user confirms.
- Entries say what changed for the user; commit subjects are evidence, not text to copy.
