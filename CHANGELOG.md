# Changelog

## [2.0.0] - 2026-11-22

### Changed

- **Breaking:** Run every flow on one common path from request to handover, each ending with the result approved in the user's own words ([`2f9f8e0`](https://github.com/an-dr/agents/commit/2f9f8e0))
- **Breaking:** Rename the Spec-driven flow to Spec and the approval gates, and require `--wip-data-skill` for `an-dr-dev-integrate` ([`2f9f8e0`](https://github.com/an-dr/agents/commit/2f9f8e0))
- **Breaking:** Port every skill script and test runner from PowerShell to Python, so Python 3 replaces PowerShell 7 as the prerequisite ([`d1fc14e`](https://github.com/an-dr/agents/commit/d1fc14e))
- End Vibe with handover instead of landing its branch ([`2919177`](https://github.com/an-dr/agents/commit/2919177))
- Land amendments on `dev` and move `main` only by tested fast-forward promotion ([`4bf287f`](https://github.com/an-dr/agents/commit/4bf287f))
- Raise skill versions only at a release or pre-release ([`6083926`](https://github.com/an-dr/agents/commit/6083926))
- Package the release as an [Agent Plugins](https://agent-plugins.org/) plugin with every skill at `skills/<name>/` ([`8c7de42`](https://github.com/an-dr/agents/commit/8c7de42), [`5f7686e`](https://github.com/an-dr/agents/commit/5f7686e))
- Move release notes from `docs/releases/` to this `CHANGELOG.md` ([`aad1053`](https://github.com/an-dr/agents/commit/aad1053))

### Added

- Add pre-releases tagged `v<version>-pre.<n>` and published as GitHub pre-releases ([`743cdc8`](https://github.com/an-dr/agents/commit/743cdc8))
- Add `DO-NOT-MERGE:` commits that carry the workflow state and that integration drops ([`c14cc2a`](https://github.com/an-dr/agents/commit/c14cc2a))
- Add a weakening check and a fresh-context doubt pass to `an-dr-dev-review` ([`f5dbb0d`](https://github.com/an-dr/agents/commit/f5dbb0d))
- Add artifact declarations in skill metadata and `an-dr-files-find-destination` ([`2c7ed54`](https://github.com/an-dr/agents/commit/2c7ed54))
- Add a branch-scoped lab notebook to the workflow state, with `an-dr-concept-lab-notebook` ([`fef46c0`](https://github.com/an-dr/agents/commit/fef46c0))
- Add `scripts/` with one script per everyday task: test, package, install, verify, graph ([`08b1bb7`](https://github.com/an-dr/agents/commit/08b1bb7))

## [1.0.0] - 2026-11-15

*First release.*

[2.0.0]: https://github.com/an-dr/agents/releases/tag/v2.0.0
[1.0.0]: https://github.com/an-dr/agents/releases/tag/v1.0.0
