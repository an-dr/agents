# Changelog

Each section is one release; the release workflow publishes a version's section as its GitHub release notes.

## 2.0.0

Every flow now runs on one common path from request to handover, the skill scripts run on Python instead of PowerShell, and releases get a dev-to-main cycle with pre-releases.

- **Breaking — one common path:** every flow walks Request → Design → Plan → build iterations → Approval → Handover, and each ends with the result approved. Approvals are recorded from the user's own words.
- **Breaking — renames:** the Spec-driven flow is now Spec, the approval gates are renamed, and `an-dr-dev-integrate` needs `--wip-data-skill`.
- **Breaking — Python scripts:** every skill script and test runner is Python; the `.ps1` scripts are gone, so call them as `python <script>.py`. Python 3 replaces PowerShell 7 as the prerequisite.
- **Vibe ends with handover:** Vibe no longer lands its branch; integration happens only when you ask for it.
- **DO-NOT-MERGE commits:** workflow state travels in one `DO-NOT-MERGE:` commit at the branch tip, which integration drops; integration refuses a branch with a revert or a tmp file in a commit that lands.
- **Release cycle:** amendments land on `dev`, `main` moves only by tested fast-forward promotion, and pre-releases are tagged `v<version>-pre.<n>` and published as GitHub pre-releases. Pull requests target `dev`; see `CONTRIBUTING.md`.
- **Review checks:** `an-dr-dev-review` flags weakened checks and offers a fresh-context doubt pass on a non-trivial decision.
- **Skill versions:** skill versions are raised only at a release or pre-release, never on `dev`.
- **Artifact destinations:** skills declare the artifacts they write in their metadata, and `an-dr-files-find-destination` places every generated file.
- **Lab notebook:** workflows keep an append-only notebook of hypotheses, results, dead ends, and decisions with `add-note`; it ends with the branch. See `an-dr-concept-lab-notebook`.
- **Agent Plugins package:** the release zip is an [Agent Plugins](https://agent-plugins.org/) plugin, with `plugin.json` and every skill at `skills/<name>/`; the repository keeps its type folders.
- **Changelog:** release notes live in one root `CHANGELOG.md`, a section per version, instead of `docs/releases/`.

## 1.0.0

The first versioned release of the agents process: the engineering policy and its skills, packaged as one zip.

- **Package:** `agents-1.0.0.zip` holds `AGENTS.md`, `README.md`, `VERSION`, `LICENSE`, and every skill except those under `skills/_repository`, which only maintain this repository. `SHA256SUMS` lists its checksum.
- **Flows:** Vibe, Spec-driven, and Supervised, each started through the workflow controller, with stages, gates, and a handoff kept in `tmp-agent-wip.json` and shown on a live progress page.
- **Work-in-progress data:** `an-dr-ai-use-wip-data` is the one way to read and write `tmp-agent-wip.json`, with a strict register of sections, owners, fields, and readers.
- **Integration onto any base:** a branch lands on the branch it started from, `dev` as well as `main`, and every `tmp-` file is stripped from its history on the way.
