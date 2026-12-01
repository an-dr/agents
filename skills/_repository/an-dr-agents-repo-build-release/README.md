# an-dr-agents-repo-build-release

Versions this repository and publishes it as a package, so a user can take a known version of the policy and its skills instead of whatever a branch holds today.

## When it runs

- You ask for a release of this repository.
- You want to see what a package would contain.

## How it works

The version lives in `VERSION` at the root, and each release has its notes in `CHANGELOG.md`, in [Common Changelog](https://common-changelog.org/) format; changes collect in its Unreleased section until a release turns it into the version's entry; the package step writes the version's release, or Unreleased for a pre-release, to `release-notes.md` for the GitHub release. `scripts/package.py` builds `agents-<version>.zip`, an [Agent Plugins](https://agent-plugins.org/) plugin: `plugin.json` from `packaging/agent-plugin/` stamped with the version, the policy (`AGENTS.md`), `README.md`, `VERSION`, `LICENSE`, and every skill except those under `skills/_repository`, which only maintain this repository, flattened from `skills/<category>/<name>/` to `skills/<name>/` with the links between them rewritten. `scripts/promote.py` moves `main` to the release commit: from a clean `dev` it runs the full checks on that commit and fast-forwards `main`, never forcing. Pushing a `v<version>` tag makes `.github/workflows/release.yml` rerun every check, package, and publish the GitHub release with the notes, the zip, and its checksum.

## What you get

- `agents-<version>.zip` and `SHA256SUMS` on the GitHub release for the tag.

## Related

- [an-dr-git-modify-history](../../actions/an-dr-git-modify-history/README.md) — records the release commit.
