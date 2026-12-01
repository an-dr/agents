# Changelog

## [2.0.0] - 2026-12-01

*One common path for every flow, Python scripts in place of PowerShell, and an Agent Plugins package.*

### Changed

- **Breaking:** Run every flow on one common path from request to handover, each ending with the result approved in the user's own words ([`2f9f8e0`](https://github.com/an-dr/agents/commit/2f9f8e0))
- **Breaking:** Rename the Spec-driven flow to Spec and the approval gates, and require `--wip-data-skill` for `an-dr-dev-integrate` ([`2f9f8e0`](https://github.com/an-dr/agents/commit/2f9f8e0))
- **Breaking:** Rename `an-dr-architecture-fix-dependencies` to `an-dr-architecture-review-components`, which now also judges component cohesion and stability metrics ([`d3041fa`](https://github.com/an-dr/agents/commit/d3041fa))
- **Breaking:** Port every skill script and test runner from PowerShell to Python, so Python 3 replaces PowerShell 7 as the prerequisite ([`d1fc14e`](https://github.com/an-dr/agents/commit/d1fc14e))
- End Vibe with handover instead of landing its branch ([`2919177`](https://github.com/an-dr/agents/commit/2919177))
- Land amendments on `dev` and move `main` only by tested fast-forward promotion ([`4bf287f`](https://github.com/an-dr/agents/commit/4bf287f))
- Raise skill versions only at a release or pre-release ([`6083926`](https://github.com/an-dr/agents/commit/6083926))
- Package the release as an [Agent Plugins](https://agent-plugins.org/) plugin with every skill at `skills/<name>/` ([`8c7de42`](https://github.com/an-dr/agents/commit/8c7de42), [`5f7686e`](https://github.com/an-dr/agents/commit/5f7686e))
- Move release notes from `docs/releases/` to this `CHANGELOG.md` in Common Changelog format ([`aad1053`](https://github.com/an-dr/agents/commit/aad1053), [`22715f4`](https://github.com/an-dr/agents/commit/22715f4))

### Added

- Add pre-releases tagged `v<version>-pre.<n>` and published as GitHub pre-releases ([`743cdc8`](https://github.com/an-dr/agents/commit/743cdc8))
- Add `DO-NOT-MERGE:` commits that carry the workflow state and that integration drops ([`c14cc2a`](https://github.com/an-dr/agents/commit/c14cc2a))
- Add a weakening check and a fresh-context doubt pass to `an-dr-dev-review` ([`f5dbb0d`](https://github.com/an-dr/agents/commit/f5dbb0d))
- Add artifact declarations in skill metadata and `an-dr-files-find-destination` ([`2c7ed54`](https://github.com/an-dr/agents/commit/2c7ed54))
- Add a branch-scoped lab notebook to the workflow state, with `an-dr-concept-lab-notebook` ([`fef46c0`](https://github.com/an-dr/agents/commit/fef46c0))
- Add `scripts/` with one script per everyday task: test, package, install, verify, graph ([`08b1bb7`](https://github.com/an-dr/agents/commit/08b1bb7))
- Add `an-dr-convention-common-changelog` with a changelog checker ([`22715f4`](https://github.com/an-dr/agents/commit/22715f4))
- Add `an-dr-concept-clean-components` with the cohesion, stability, and abstraction principles of components ([`d3041fa`](https://github.com/an-dr/agents/commit/d3041fa))
- Add `set-branch` to the workflow controller to reassign the work branch or the base ([`5eb5e3e`](https://github.com/an-dr/agents/commit/5eb5e3e))
- Add `an-dr-dev-write-changelog` to keep the Unreleased section current as work lands ([`63a6a4d`](https://github.com/an-dr/agents/commit/63a6a4d))
- Add `an-dr-concept-coding-principles` with SOLID, DRY, KISS, and YAGNI, used by design, implementation, and review, and require every concept to depend on no other skill ([`6802d0d`](https://github.com/an-dr/agents/commit/6802d0d))

### Fixed

- Continue the next build iteration on the recorded work branch instead of deadlocking on a new one ([`5eb5e3e`](https://github.com/an-dr/agents/commit/5eb5e3e))
- Point package links to files left out of the zip at the repository on GitHub ([`ba39376`](https://github.com/an-dr/agents/commit/ba39376))
- Stop the Markdown check from reporting link reference definitions as a hard-wrapped paragraph ([`f0caf98`](https://github.com/an-dr/agents/commit/f0caf98))

## [1.0.0] - 2026-11-15

*First release.*

[2.0.0]: https://github.com/an-dr/agents/releases/tag/v2.0.0
[1.0.0]: https://github.com/an-dr/agents/releases/tag/v1.0.0
