# an-dr-dev-write-changelog

Writes `CHANGELOG.md` from the commits since the latest release tag, in the [Common Changelog](https://common-changelog.org/) format with an Unreleased section as in [Keep a Changelog](https://keepachangelog.com/).

## When it runs

When changes should be recorded, before a release or pre-release, or when you ask to update or fix a changelog.

## How it works

```mermaid
flowchart LR
  C[Commits since the latest release tag] --> W[User-facing entries]
  W --> U[Unreleased section]
  U -- release --> V["## [version] - date"]
```

Commits that a user never notices are left out, commits behind one change share an entry, and commits already referenced are not added twice. Pre-releases publish Unreleased as their notes; a release renames it to the version's entry.

## What you get

A `CHANGELOG.md` that passes the convention's checker, with every entry linked to its commits.

## Related skills

- [an-dr-convention-common-changelog](../../conventions/an-dr-convention-common-changelog/README.md) — the format and the checker.
- [an-dr-agents-repo-build-release](../../_repository/an-dr-agents-repo-build-release/README.md) — uses it for this repository's releases.
