# Changelog

## [3.0.0] - 2026-12-22

*Live progress of every flow through Transparent Agent, commits a person can review, and new skills for pull requests, learning guides, and improving any input.*

### Changed

- **Breaking:** Rename `an-dr-convention-commit-message` to `an-dr-convention-commit`, which now also asks for one purpose and at most 1000 changed lines per commit ([`37c93c1`](https://github.com/an-dr/agents/commit/37c93c1))
- **Breaking:** Rename `an-dr-ai-collect-input` to `an-dr-general-collect-input`, in a new `general` group ([`f01d500`](https://github.com/an-dr/agents/commit/f01d500))
- **Breaking:** Structure commit bodies as optional Problem, Changes, and Trade-offs sections, so a bullet list without a label fails the check ([`7849373`](https://github.com/an-dr/agents/commit/7849373))
- **Breaking:** Keep submodules in `external/` instead of `vendor/`, except in Rust projects ([`ce1b234`](https://github.com/an-dr/agents/commit/ce1b234))
- **Breaking:** Report every flow through the [Transparent Agent](https://github.com/an-dr/transparent-agent) skill, which the workflow controller now requires as `--transparent-agent-skill` ([`e803c9d`](https://github.com/an-dr/agents/commit/e803c9d))
- Move the workflow state to `.transparent-agent/progress.an-dr-agents.json`; a state in `tmp-agent-wip.json` is still read ([`e803c9d`](https://github.com/an-dr/agents/commit/e803c9d))
- Strip `.transparent-agent/` at handover and refuse a branch that would land it ([`fe1368e`](https://github.com/an-dr/agents/commit/fe1368e))
- Ask for a clean, consistent change instead of the smallest one, and fix every place the change makes wrong ([`37c93c1`](https://github.com/an-dr/agents/commit/37c93c1))
- Keep references that only the conversation explains out of deliverables, and report them as slop ([`e613d58`](https://github.com/an-dr/agents/commit/e613d58))
- Run only the affected tests locally, with the commands and flags of CI, unless the user asks for a full run ([`33a7b5f`](https://github.com/an-dr/agents/commit/33a7b5f))
- Refuse a squash of more than 1000 changed lines ([`b135e01`](https://github.com/an-dr/agents/commit/b135e01))
- Count the `(#N)` suffix of a squash merge in the subject length and warn on long subject prefixes ([`a01f1cc`](https://github.com/an-dr/agents/commit/a01f1cc))
- Replace the Auto theme of HTML pages with Light by default and a Print theme in colours darkened for paper ([`24a055f`](https://github.com/an-dr/agents/commit/24a055f))
- Publish pre-releases from `main` as release candidates ([`0f20889`](https://github.com/an-dr/agents/commit/0f20889))
- Keep several done conditions of a flow as a list, on the progress page too ([`41121d2`](https://github.com/an-dr/agents/commit/41121d2))
- Describe each feature of a change in product terms in the change report ([`4345793`](https://github.com/an-dr/agents/commit/4345793))

### Added

- Add Quick and Multipass modes to `an-dr-dev-review`; Multipass is experimental and runs six fresh-context passes, among them human understanding and context overflow ([`f5abaff`](https://github.com/an-dr/agents/commit/f5abaff))
- Add Antigravity to the installer, the install checks, and the question tools ([`4aca4e6`](https://github.com/an-dr/agents/commit/4aca4e6))
- Install and package skills from other repositories, starting with `transparent-agent` ([`047e099`](https://github.com/an-dr/agents/commit/047e099))
- Add `an-dr-convention-pull-request` with a checker, used when opening and editing requests ([`872cee0`](https://github.com/an-dr/agents/commit/872cee0))
- Add `an-dr-dev-explain-changes`, which writes an HTML learning guide to a change you build on ([`5883aa4`](https://github.com/an-dr/agents/commit/5883aa4))
- Add `an-dr-general-improve`, which improves any input by questioning its least certain, most important parts first ([`6f8e3f2`](https://github.com/an-dr/agents/commit/6f8e3f2))
- Add `an-dr-files-build-markdown-html`, which turns a Markdown file into a report-style page with the same words ([`f5a08e9`](https://github.com/an-dr/agents/commit/f5a08e9))

### Fixed

- Hand over a branch whose workflow state was committed more than once, instead of failing to strip it ([`1edf824`](https://github.com/an-dr/agents/commit/1edf824))
- Record, check, and land commits with any text on Windows, instead of crashing on characters outside its code page ([`8b8788a`](https://github.com/an-dr/agents/commit/8b8788a))
- Report the tests that ran at the end of a flow instead of confirming a full run that never happened ([`b86f8fc`](https://github.com/an-dr/agents/commit/b86f8fc))
- Reject commit messages that credit Antigravity as an author ([`83de979`](https://github.com/an-dr/agents/commit/83de979))
- Stop `tests/run-all.py` from failing on Windows consoles that do not use UTF-8 ([`ac0a791`](https://github.com/an-dr/agents/commit/ac0a791))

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

[3.0.0]: https://github.com/an-dr/agents/releases/tag/v3.0.0
[2.0.0]: https://github.com/an-dr/agents/releases/tag/v2.0.0
[1.0.0]: https://github.com/an-dr/agents/releases/tag/v1.0.0
