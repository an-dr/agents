# an-dr-convention-common-changelog

The changelog format: [Common Changelog](https://common-changelog.org/) in a root `CHANGELOG.md`, an optional Unreleased section as in Keep a Changelog, one dated release per version, changes grouped by kind, one imperative line per change with a link to its commit.

## When it runs

A convention is read, never run. Skills load it when writing or reviewing release notes. `python scripts/check-changelog.py` enforces it.

## How it works

```text
# Changelog

## [1.1.0] - 2026-11-29

### Changed

- **Breaking:** rename the `--out` option to `--out-directory` ([`8c7de42`](https://github.com/owner/name/commit/8c7de42))

### Added

- Add a changelog check ([`aad1053`](https://github.com/owner/name/commit/aad1053))

[1.1.0]: https://github.com/owner/name/releases/tag/v1.1.0
```

- **Unreleased:** an optional first section with the changes since the latest release tag; pre-releases leave their changes there, and a release turns it into its entry.
- **Releases:** latest first, `## [VERSION] - DATE`.
- **Groups:** Changed, Added, Removed, Fixed, in that order.
- **Entries:** one imperative line, a linked commit, `**Breaking:**` first.

## What you get

Release notes a user can scan, where every line leads to the commit behind it, and a section a release workflow can publish as it stands.

## Related skills

- [an-dr-convention-commit-message](../an-dr-convention-commit-message/README.md) — the commits the entries reference.
