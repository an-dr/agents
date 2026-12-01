---
name: an-dr-convention-common-changelog
description: The changelog format — Common Changelog in a root CHANGELOG.md, an optional Unreleased section, one dated release per version, changes grouped as Changed, Added, Removed, Fixed, one imperative line per change with linked commit references. Use when writing, reviewing, or extracting release notes; check-changelog.py in this skill enforces it.
license: MIT
metadata:
  author: Andrei Gramakov (an-dr)
  version: "1.0.0"
  an-dr.type: convention
  an-dr.dependencies: PROHIBITED
---

# Convention: Common Changelog

Base: [Common Changelog](https://common-changelog.org/); anything not narrowed here stays as the spec defines it.

## File

- `CHANGELOG.md` at the repository root, starting with `# Changelog`.
- An optional `## [Unreleased]` section comes next, as in [Keep a Changelog](https://keepachangelog.com/): the changes since the latest release tag, with the change groups and entries of a release, no date, no notice.
- Releases follow, latest version first by semantic versioning, and nothing else: no introduction.
- Each version heading links through a reference definition after the last release: `[1.0.1]: https://github.com/owner/name/releases/tag/v1.0.1`; Unreleased links to the comparison from the latest release tag: `[Unreleased]: https://github.com/owner/name/compare/v1.0.1...HEAD`.

## Release

- Heading `## [VERSION] - YYYY-MM-DD`: VERSION is semantic, without `v`, and matches the release tag; the date is the release day.
- A release turns Unreleased into its entry, merged with nothing else; a pre-release has no entry of its own and leaves its changes in Unreleased, so the release entry reads as if pre-releases did not exist.
- Content is change groups, optionally preceded by one notice: a single emphasized sentence such as `*First release.*`.

## Change groups

- `### Changed`, `### Added`, `### Removed`, `### Fixed`, in that order, each only when it has entries, each followed only by a `- ` list.
- A deprecation is a change. There is no Deprecated or Security group.
- Entries sort breaking changes first, then by importance.

## Entries

- One line: `- Change ([ref]) (Author)`; the author is left out while one person contributes.
- The change starts with an imperative verb, makes sense without its heading, and says what a user notices, not how the code got there.
- References are Markdown links to the commits, or to the pull request when there is one: ``([`53bd922`](https://github.com/owner/name/commit/53bd922))``; several are separated by commas.
- A breaking change starts with `**Breaking:**`.
- Left out: dotfile, dev-only dependency, formatting, and test-only changes, and changes that cancel out within the release.
