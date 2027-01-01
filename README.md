<div align="center">

# 🤖 agents

[![Checks](https://github.com/an-dr/agents/actions/workflows/checks.yml/badge.svg)](https://github.com/an-dr/agents/actions/workflows/checks.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![AI Level 3](https://ai-level.dev/badge/standard/3.svg)](https://ai-level.dev/level-3) [![Agent Skills](https://img.shields.io/badge/format-Agent%20Skills-blueviolet)](https://agentskills.io/specification)

**Transparent AI development: you choose how much of your attention each change gets.**

</div>

Agent instructions, reusable skills, and a deterministic workflow controller that expose the agent's decisions, so you can understand and steer the development instead of reviewing a finished diff you never saw coming.

---

## 🎯 Why

Unseen decisions are the risk in AI development. This repository lets you choose, per task, where your attention goes: the result, the design and its documentation, or every step. Whatever you choose, the agent records requests, questions, and design choices, and it stops at gates where only your explicit approval moves the work forward. Those decisions and approvals need to survive beyond a chat session, so this repository supplies shared engineering policy and skills, with an executable controller, every flow's saved state in `.transparent-agent/progress.an-dr-agents.json`, and shared planning, live tracking, and work history through [Transparent Agent](https://github.com/an-dr/transparent-agent).

## 📑 Contents

- [🤖 agents](#-agents)
    - [🎯 Why](#-why)
    - [📑 Contents](#-contents)
    - [📦 Installation](#-installation)
    - [🚀 Quickstart](#-quickstart)
        - [Pick a flow](#pick-a-flow)
    - [🧭 How the flows work](#-how-the-flows-work)
        - [One path for every flow](#one-path-for-every-flow)
        - [What each flow adds](#what-each-flow-adds)
        - [Commits and scope](#commits-and-scope)
    - [✨ Features](#-features)
    - [🔧 Configuration](#-configuration)
    - [📦 Releases](#-releases)
    - [📚 Documentation](#-documentation)
        - [📁 Repository layout](#-repository-layout)
        - [🏷️ Skill metadata](#️-skill-metadata)
        - [🔗 Skill dependencies](#-skill-dependencies)
    - [🧰 Development](#-development)
    - [🔍 AI disclosure](#-ai-disclosure)
    - [🙏 Acknowledgements](#-acknowledgements)
    - [🤝 Contributing](#-contributing)
    - [📄 License](#-license)
    - [📈 Status](#-status)

## 📦 Installation

Install Git and Python 3.9 or later first. `main` holds the latest release or pre-release; `dev` carries unreleased work. The [PowerShell setup skill](skills/actions/an-dr-env-install-powershell/SKILL.md) remains for repositories whose tools still need `pwsh`.

```sh
git clone -b main https://github.com/an-dr/agents.git
cd agents
python scripts/install.py
python scripts/verify.py
```

The installer adds a managed policy reference and wires the skills into supported tools' user configuration. It handles Antigravity (IDE, App, IDE extensions, and CLI, via `~/.gemini/config/skills.json`), Claude Code, Codex, GitHub Copilot CLI, DeepSeek Harness, Gemini CLI, and opencode; its current skill support covers the first five, while Gemini CLI and opencode receive policy references. See the [installation skill](skills/_repository/an-dr-agents-repo-install/SKILL.md) for tool selection, updates, conflicts, and removal.

## 🚀 Quickstart

Open the project you want to change in your AI tool and name a flow in the request:

```text
Vibe: fix the parser's handling of empty input. Preserve its public API.
```

You always name the flow yourself; the agent never infers it from task size or urgency. If you don't name one, it asks before touching a file.

### Pick a flow

The three flows trade your attention for agent autonomy. Vibe needs the least of you, Supervised the most, and Spec puts your attention on the design alone.

```mermaid
quadrantChart
    title Your attention versus agent autonomy
    x-axis Little user attention --> Much user attention
    y-axis Low agent autonomy --> High agent autonomy
    quadrant-1 Supervised autonomy
    quadrant-2 Hands-off
    quadrant-3 Rare
    quadrant-4 Pair work
    Vibe: [0.15, 0.88]
    Spec: [0.5, 0.7]
    Supervised: [0.85, 0.3]
```

Two questions pick it: do you want to approve the design before any code, and if so, do you want to approve every implementation step?

```mermaid
flowchart TD
    S([Task that changes files]) --> A{Approve the design first?}
    A -- no --> V[Vibe]
    A -- yes --> C{Approve every step?}
    C -- no --> SD[Spec]
    C -- yes --> SU[Supervised]
```

| Flow       | Priority                       | You approve                                                  |
| ---------- | ------------------------------ | ------------------------------------------------------------ |
| Vibe       | the quickest loop to delivery  | the result, by running it                                    |
| Spec       | control of the system design   | the design, then the result after the review                 |
| Supervised | full understanding of the work | the scope, the design, the plan, every iteration, the result |

Work branches are pushed to the remote automatically; the base branch never is. Nothing is merged until you ask. [AGENTS.md](AGENTS.md) defines the policy, and the [workflow controller skill](skills/actions/an-dr-dev-follow-workflow/README.md) enforces its transitions.

## 🧭 How the flows work

### One path for every flow

Every flow walks the same path. The flows differ only in who does each step and where you approve.

```mermaid
stateDiagram-v2
    direction TB
    state "😎 Request" as REQUEST
    state "Build iterations" as ITERATIONS
    state "😎 Approval" as APPROVAL
    [*] --> REQUEST
    REQUEST --> DESIGN
    DESIGN --> PLAN
    PLAN --> ITERATIONS
    ITERATIONS --> APPROVAL
    APPROVAL --> PLAN
    APPROVAL --> HANDOVER
    HANDOVER --> [*]
    classDef user stroke:#d97706,stroke-width:4px
    classDef blackbox stroke-width:3px,stroke-dasharray:5 3
    class REQUEST,APPROVAL user
    class ITERATIONS blackbox
```

A 😎 block with a heavy outline is yours; a dashed box opens into the diagram below it. The arrow back from Approval is more work you ask for, which goes through the plan again.

Each build iteration is one part of the plan, taken all the way to a commit:

```mermaid
stateDiagram-v2
  direction LR
  [*] --> IMPLEMENT
  IMPLEMENT --> VERIFY
  VERIFY --> COMMIT
  COMMIT --> IMPLEMENT: next
  COMMIT --> [*]: last
```

| Step      | What always happens                                                                                                                                                                                                                         |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Request   | You say what you want. The agent turns it into four facts: problem, constraints, definition of done, and exclusions.                                                                                                                        |
| Design    | The approach: options weighed, decisions taken, a specification when the work is new, and an HTML change-proposal report (`an-dr-dev-write-proposal`) whenever user approval is required.                                                   |
| Plan      | The design cut into build iterations, each a part that can be documented, verified, and committed on its own.                                                                                                                               |
| Implement | The part's documentation first, then its code, on a work branch made from the base branch, named in the repository's own style, [Conventional Branch](https://conventionalbranch.org/) when it has none.                                    |
| Verify    | Tests for what changed and a review of the diff, with findings fixed before anyone sees the part.                                                                                                                                           |
| Commit    | A commit in the repository's own message style, Conventional Commits when it has none, pushed automatically to the work branch.                                                                                                             |
| Approval  | You approve the result, ask for more, or drop it.                                                                                                                                                                                           |
| Handover  | Commits regrouped into their final state, leftovers removed, work files stripped, every `DO-NOT-MERGE:` commit dropped, state kept local only, request marked ready, and readiness verified: ready to merge by anyone, even without agents. |

Rules that hold in every flow:

- **Iterations are checkpoints.** Each one ends committed and pushed, so a long build resumes from the last finished part, on another session or machine, and a failing check points at one part.
- **Progress is shared early.** The work branch gets a draft pull or merge request as soon as it exists, on GitHub, GitLab, or a similar platform, instead of staying on one machine. Without a remote, platform CLI, or login, the agent says so and goes on.
- **Flows don't integrate.** Handover prepares the branch to be integrated. When you ask, `an-dr-dev-integrate` lands it onto its base.
- **Work state travels with the branch.** `.transparent-agent/progress.an-dr-agents.json` holds the flow, stage, base branch, approvals, and handoff; `.transparent-agent/progress.json` holds the concrete plan, live tracking, and earlier work history for `python .transparent-agent/open-progress.py` (`h` browses history in the terminal) and any other agent or tool that reads the [Transparent Agent](https://github.com/an-dr/transparent-agent) standard. The standard's own skill leads planning, tracking, and history; it is a submodule here and is installed with the other skills.

### What each flow adds

Each flow is the common path above with these additions:

| Flow       | Additional approvals                                            | Additional rules                                                                                                |
| ---------- | --------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| Vibe       | —                                                               | —                                                                                                               |
| Spec       | • Design                                                        | —                                                                                                               |
| Supervised | • Request scope<br>• Design<br>• Plan<br>• Each build iteration | • You explain the design; the agent polishes it<br>• Each build iteration is committed only after your approval |

### Commits and scope

Two rules hold in every flow, and outside one. [AGENTS.md](AGENTS.md#human-friendly-commits) states them; planning, regrouping, and review apply them.

**Human-friendly commits.** Every commit is one a person can review: one clear purpose, at most 1000 changed lines, usually 100 to 400, and an informative, concise message. Fragments join the commit they complete; a small change with its own purpose stays separate. The sizes come from [Google's Engineering Practices](https://google.github.io/eng-practices/review/developer/small-cls.html) and [SmartBear's study of a Cisco team](https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/); [an-dr-convention-commit](skills/conventions/an-dr-convention-commit/SKILL.md) holds them with the message format, what is counted, and what is exempt.

**Clean, not minimal.** The goal is a consistent result, not the smallest diff. When a change makes callers, names, tests, documentation, or a decision elsewhere wrong, the agent follows the chain and fixes them in the same change. It stops where the logic is consistent again, without rewriting what still works, and proposes the rest as a new build iteration when the chain passes the commit size or the request.

## ✨ Features

- Shared engineering instructions available across projects through one global installation.
- Three flows by attention — Vibe, Spec, Supervised — with explicit gates, resumable state, and live progress.
- Self-contained skills for specification, implementation, debugging, testing, review, documentation, and Git operations.
- HTML reports for code reviews, project overviews, and completed changes.
- Deterministic script checks and separate, explicitly requested agent evaluations.
- Flows that hand over a clean branch, and integration as a separate step you ask for: through pull or merge requests with the repository's merge method, or a local fallback that rebases before landing.

## 🔧 Configuration

A global installation engages the workflow policy when the host project's root `AGENTS.md` or `CLAUDE.md` references this clone, an active `.transparent-agent/progress.an-dr-agents.json` exists, or the user names a flow or one of its skills. Otherwise the skills remain available on request. Add a reference to the clone's [AGENTS.md](AGENTS.md) in the host's instruction file when the project should opt in permanently.

The installer's `-Tools` parameter limits which tools are configured. Re-run the installer after adding skills or moving the clone. [Installation verification](skills/_repository/an-dr-agents-repo-verify-installation/SKILL.md) distinguishes broken links, missing project opt-in, and a running tool failing to load the policy.

Generated skill outputs live under `.tmp-ai-gen/` according to the [artifact layout convention](skills/conventions/an-dr-convention-artifact-layout/SKILL.md). HTML diagram rendering requires a local Chromium-based browser; the [HTML report convention](skills/conventions/an-dr-convention-html-report/SKILL.md) describes rendering and visual verification.

## 📦 Releases

Each release is a version in [VERSION](VERSION), with notes in [CHANGELOG.md](CHANGELOG.md) in [Common Changelog](https://common-changelog.org/) format, collected under Unreleased until the release, published on GitHub as `agents-<version>.zip`, an [Agent Plugins](https://agent-plugins.org/) plugin: `plugin.json` with the release's version, the policy, this README, the license, and every skill except those under `skills/_repository`, which only maintain this repository. The repository groups skills by type; the package flattens them to `skills/<name>/`, where plugin clients look, and rewrites the links between them. Releases are tagged `v<version>` on `main`, and pre-releases `v<version>-pre.<n>` on `dev`, published as GitHub pre-releases. Day-to-day amendments land on `dev`; `main` only receives promoted releases and hotfixes. The [release skill](skills/_repository/an-dr-agents-repo-build-release/SKILL.md) owns these branch and tag rules and builds and publishes each release.

## 📚 Documentation

- [Engineering policy](AGENTS.md): workflow selection, approvals, delivery, and Git rules.
- [Skill catalog](skills/README.md): actions, concepts, conventions, and repository maintenance skills.
- [Testing guide](tests/README.md): local checks, evaluation requests, fixtures, and coverage limits.
- [Skill testing convention](skills/conventions/an-dr-convention-agent-skill-testing/SKILL.md): the evaluation contract and execution environment.

### 📁 Repository layout

| Path                                 | Purpose                                                                                                                                                   |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `AGENTS.md`                          | Policy entry point                                                                                                                                        |
| `packaging/agent-plugin/plugin.json` | [Agent Plugins](https://agent-plugins.org/) manifest the release package is built from; its version comes from `VERSION`                                  |
| `VERSION`                            | The repository's version, released as `agents-<version>.zip`                                                                                              |
| `CHANGELOG.md`                       | Notes for each release, one section per version                                                                                                           |
| `skills/actions/`                    | Procedures the agent performs                                                                                                                             |
| `skills/concepts/`                   | Principles applied when their subject is in play                                                                                                          |
| `skills/conventions/`                | Artifact formats and their mechanical checks                                                                                                              |
| `skills/_repository/`                | Maintenance and installation of this repository                                                                                                           |
| `scripts/`                           | One script per everyday task: test, package, install, verify, graph                                                                                       |
| `external/`                          | Skills from other repositories, as git submodules; installed and packaged with the others                                                                 |
| `tests/run-all.py`                   | Discovery of every skill test runner                                                                                                                      |
| `.tmp-ai-gen/`                       | Ignored artifacts that skills generate; the [artifact layout convention](skills/conventions/an-dr-convention-artifact-layout/SKILL.md) owns its structure |

### 🏷️ Skill metadata

Every `SKILL.md` is plain [Agent Skills](https://agentskills.io/specification) format. This repository adds the following keys under `metadata`. Tools that don't know them still load the skill. [frontmatter.md](skills/conventions/an-dr-convention-agent-skill/references/frontmatter.md) defines them and `check-skills.py` checks them.

| Key                         | Required    | Value                                                                                                                      | Example                            |
| --------------------------- | ----------- | -------------------------------------------------------------------------------------------------------------------------- | ---------------------------------- |
| `author`                    | yes         | who wrote the skill                                                                                                        | `Andrei Gramakov (an-dr)`          |
| `version`                   | yes         | the skill's quoted semantic version                                                                                        | `"1.1.0"`                          |
| `an-dr.type`                | yes         | `action` (a procedure to run), `concept` (a principle), or `convention` (a format); concepts and conventions only describe | `action`                           |
| `an-dr.dependencies`        | yes         | every skill this skill names, space-separated; `none`, or `PROHIBITED` for a skill that may name none                      | `an-dr-convention-artifact-layout` |
| `an-dr.artifact.kind`       | no          | the one artifact kind this skill writes; each kind has one owner skill, and `other` is reserved                            | `code-review`                      |
| `an-dr.artifact.pin-latest` | with `kind` | `true` when the newest artifact is pinned as the kind's latest copy, else `false`                                          | `true`                             |
| `an-dr.artifact.internal`   | no          | `true` when the kind is the skill's own working state rather than output for the user; it keeps no latest copy             | `true`                             |

### 🔗 Skill dependencies

Skills declare the other skills they name through `metadata.an-dr.dependencies`. The [skill convention](skills/conventions/an-dr-convention-agent-skill/SKILL.md) defines this contract and the portability rules: each skill owns its files, and callers pass the location of another skill's public script rather than assuming an installation layout.

The [dependency builder](skills/_repository/an-dr-agents-repo-build-dependencies/SKILL.md) derives the graph below from those declarations. Arrows point from a skill to its declared dependencies. Isolated skills are omitted; the graph describes instruction dependencies, rather than every runtime script call.

<details><summary>Show the generated dependency graph</summary>

<!-- skill-dependencies begin -->

```mermaid
flowchart LR
    %% diagram-budget: exempt generated reference graph of every skill
    subgraph g_repository["Repository"]
        an-dr-agents-analyze-session
        an-dr-agents-repo-build-dependencies
        an-dr-agents-repo-build-release
        an-dr-agents-repo-convention-skills
        an-dr-agents-repo-install
        an-dr-agents-repo-modify
        an-dr-agents-repo-verify-installation
    end
    subgraph g_actions["Actions"]
        an-dr-ai-review-instruction
        an-dr-ai-skill-implement-test
        an-dr-ai-skill-test
        an-dr-ai-use-user-interface
        an-dr-ai-use-wip-data
        an-dr-ai-write-instruction
        an-dr-architecture-review-components
        an-dr-dev-analyze-changes
        an-dr-dev-analyze-slop
        an-dr-dev-assign-ai-level
        an-dr-dev-debug
        an-dr-dev-design
        an-dr-dev-explain-changes
        an-dr-dev-follow-workflow
        an-dr-dev-implement-adversarial-ut
        an-dr-dev-implement-code
        an-dr-dev-implement-pipeline
        an-dr-dev-integrate
        an-dr-dev-review
        an-dr-dev-test
        an-dr-dev-write-changelog
        an-dr-dev-write-documentation
        an-dr-dev-write-proposal
        an-dr-dev-write-readme
        an-dr-dev-write-specification
        an-dr-env-install-powershell
        an-dr-files-build-markdown-html
        an-dr-files-build-report
        an-dr-files-find-destination
        an-dr-files-make-screengif
        an-dr-files-make-screenshot
        an-dr-general-collect-input
        an-dr-general-improve
        an-dr-git-modify-history
        an-dr-project-write-overview
        an-dr-text-analyze-slop
        an-dr-text-verify-claims
        an-dr-text-write-curated
    end
    subgraph g_concepts["Concepts"]
        an-dr-concept-ai-slop
        an-dr-concept-clean-components
        an-dr-concept-clean-dependencies
        an-dr-concept-coding-principles
        an-dr-concept-dark-cockpit
        an-dr-concept-evidence-grounding
        an-dr-concept-lab-notebook
        an-dr-concept-single-authority
    end
    subgraph g_conventions["Conventions"]
        an-dr-convention-adr
        an-dr-convention-agent-skill
        an-dr-convention-agent-skill-testing
        an-dr-convention-ai-level
        an-dr-convention-artifact-layout
        an-dr-convention-branch-name
        an-dr-convention-code
        an-dr-convention-commit
        an-dr-convention-common-changelog
        an-dr-convention-diagram
        an-dr-convention-documentation
        an-dr-convention-html-repo-style
        an-dr-convention-html-report
        an-dr-convention-layout
        an-dr-convention-markdown
        an-dr-convention-pull-request
        an-dr-convention-readme
        an-dr-convention-script
        an-dr-convention-use-case
    end
    subgraph g_external["From other repositories"]
        transparent-agent
    end
    an-dr-agents-analyze-session --> an-dr-agents-repo-modify
    an-dr-agents-repo-build-dependencies --> an-dr-ai-use-user-interface & an-dr-convention-agent-skill
    an-dr-agents-repo-build-release --> an-dr-ai-use-user-interface & an-dr-dev-write-changelog & an-dr-git-modify-history
    an-dr-agents-repo-convention-skills --> an-dr-agents-repo-build-release & an-dr-ai-skill-implement-test & an-dr-ai-skill-test & an-dr-convention-agent-skill & an-dr-dev-test & an-dr-dev-write-documentation & an-dr-convention-agent-skill-testing
    an-dr-agents-repo-install --> an-dr-ai-skill-test
    an-dr-agents-repo-modify --> an-dr-agents-repo-build-release & an-dr-agents-repo-convention-skills & an-dr-agents-repo-install & an-dr-agents-repo-verify-installation & an-dr-ai-review-instruction & an-dr-ai-use-user-interface & an-dr-ai-skill-implement-test & an-dr-ai-skill-test & an-dr-ai-write-instruction & an-dr-convention-agent-skill & an-dr-convention-markdown & an-dr-convention-script & an-dr-git-modify-history & transparent-agent
    an-dr-agents-repo-verify-installation --> an-dr-agents-repo-build-release & an-dr-agents-repo-install & an-dr-ai-skill-implement-test & an-dr-ai-skill-test & an-dr-ai-use-wip-data & an-dr-convention-commit
    an-dr-ai-review-instruction --> an-dr-ai-use-user-interface
    an-dr-ai-skill-implement-test --> an-dr-ai-write-instruction & an-dr-convention-agent-skill & an-dr-convention-script & an-dr-convention-agent-skill-testing
    an-dr-ai-skill-test --> an-dr-ai-skill-implement-test & an-dr-ai-use-user-interface & an-dr-files-build-report & an-dr-convention-script & an-dr-convention-agent-skill-testing
    an-dr-ai-use-user-interface --> an-dr-concept-dark-cockpit & an-dr-convention-html-repo-style & an-dr-files-find-destination
    an-dr-ai-write-instruction --> an-dr-ai-review-instruction & an-dr-concept-ai-slop & an-dr-convention-markdown & an-dr-dev-write-documentation
    an-dr-architecture-review-components --> an-dr-ai-use-user-interface & an-dr-concept-clean-components & an-dr-concept-clean-dependencies & an-dr-files-build-report & an-dr-convention-html-report
    an-dr-dev-analyze-changes --> an-dr-concept-ai-slop & an-dr-convention-diagram & an-dr-files-build-report & an-dr-convention-html-report & an-dr-dev-write-documentation
    an-dr-dev-analyze-slop --> an-dr-ai-review-instruction & an-dr-ai-use-user-interface & an-dr-concept-ai-slop & an-dr-files-build-report & an-dr-convention-html-report
    an-dr-dev-assign-ai-level --> an-dr-ai-use-user-interface & an-dr-convention-ai-level
    an-dr-dev-design --> an-dr-ai-use-user-interface & an-dr-concept-coding-principles & an-dr-convention-adr & an-dr-convention-documentation & an-dr-convention-use-case & an-dr-dev-write-documentation
    an-dr-dev-explain-changes --> an-dr-concept-ai-slop & an-dr-concept-evidence-grounding & an-dr-convention-diagram & an-dr-convention-html-repo-style & an-dr-convention-html-report & an-dr-dev-analyze-changes & an-dr-files-build-report
    an-dr-dev-follow-workflow --> an-dr-ai-use-user-interface & an-dr-ai-use-wip-data & an-dr-concept-lab-notebook & an-dr-convention-adr & an-dr-convention-branch-name & an-dr-convention-commit & an-dr-dev-analyze-changes & an-dr-dev-debug & an-dr-dev-design & an-dr-dev-implement-code & an-dr-dev-implement-pipeline & an-dr-dev-integrate & an-dr-dev-review & an-dr-dev-test & an-dr-dev-write-documentation & an-dr-dev-write-proposal & an-dr-dev-write-readme & an-dr-dev-write-specification & an-dr-git-modify-history & transparent-agent
    an-dr-dev-implement-code --> an-dr-concept-evidence-grounding & an-dr-convention-adr & an-dr-convention-code & an-dr-convention-layout & an-dr-dev-write-documentation & an-dr-git-modify-history
    an-dr-dev-implement-pipeline --> an-dr-ai-use-user-interface & an-dr-convention-code
    an-dr-dev-integrate --> an-dr-ai-use-user-interface & an-dr-ai-use-wip-data & an-dr-convention-commit & an-dr-convention-pull-request & an-dr-git-modify-history
    an-dr-dev-review --> an-dr-ai-use-user-interface & an-dr-concept-ai-slop & an-dr-concept-clean-components & an-dr-concept-clean-dependencies & an-dr-concept-coding-principles & an-dr-concept-evidence-grounding & an-dr-convention-code & an-dr-convention-documentation & an-dr-convention-html-repo-style & an-dr-convention-html-report & an-dr-convention-layout & an-dr-convention-commit & an-dr-dev-test & an-dr-files-find-destination & an-dr-git-modify-history
    an-dr-dev-test --> an-dr-ai-use-user-interface & an-dr-dev-implement-adversarial-ut
    an-dr-dev-write-changelog --> an-dr-ai-use-user-interface & an-dr-convention-common-changelog
    an-dr-dev-write-documentation --> an-dr-ai-use-user-interface & an-dr-concept-ai-slop & an-dr-convention-adr & an-dr-convention-diagram & an-dr-convention-documentation & an-dr-convention-markdown & an-dr-convention-use-case
    an-dr-dev-write-proposal --> an-dr-concept-ai-slop & an-dr-convention-diagram & an-dr-convention-html-report & an-dr-dev-write-documentation & an-dr-files-build-report
    an-dr-dev-write-readme --> an-dr-ai-use-user-interface & an-dr-dev-assign-ai-level & an-dr-convention-markdown & an-dr-convention-readme & an-dr-dev-write-documentation & an-dr-files-make-screengif & an-dr-files-make-screenshot
    an-dr-dev-write-specification --> an-dr-ai-use-user-interface & an-dr-concept-clean-components & an-dr-concept-clean-dependencies & an-dr-convention-adr & an-dr-convention-documentation & an-dr-convention-use-case & an-dr-dev-write-documentation
    an-dr-env-install-powershell --> an-dr-ai-use-user-interface
    an-dr-files-build-markdown-html --> an-dr-files-build-report
    an-dr-files-build-report --> an-dr-convention-html-repo-style & an-dr-convention-html-report & an-dr-files-find-destination
    an-dr-files-find-destination --> an-dr-convention-artifact-layout
    an-dr-files-make-screengif --> an-dr-files-make-screenshot
    an-dr-files-make-screenshot --> an-dr-convention-documentation & an-dr-files-build-report
    an-dr-general-collect-input --> an-dr-ai-use-user-interface & an-dr-concept-ai-slop & an-dr-concept-evidence-grounding
    an-dr-general-improve --> an-dr-ai-use-user-interface & an-dr-concept-ai-slop & an-dr-concept-evidence-grounding
    an-dr-git-modify-history --> an-dr-convention-commit
    an-dr-project-write-overview --> an-dr-concept-ai-slop & an-dr-files-build-report & an-dr-convention-html-report & an-dr-dev-write-documentation
    an-dr-text-analyze-slop --> an-dr-ai-use-user-interface & an-dr-concept-ai-slop & an-dr-files-build-report & an-dr-convention-html-report
    an-dr-text-verify-claims --> an-dr-ai-use-user-interface & an-dr-files-build-report & an-dr-convention-html-report
    an-dr-text-write-curated --> an-dr-ai-use-user-interface & an-dr-text-verify-claims & an-dr-text-analyze-slop & an-dr-convention-artifact-layout
    an-dr-convention-agent-skill --> an-dr-concept-clean-dependencies & an-dr-convention-script & an-dr-convention-agent-skill-testing & an-dr-convention-markdown
    an-dr-convention-code --> an-dr-concept-ai-slop & an-dr-concept-clean-components & an-dr-concept-clean-dependencies & an-dr-concept-coding-principles & an-dr-convention-layout & an-dr-convention-commit
    an-dr-convention-documentation --> an-dr-convention-adr & an-dr-convention-diagram & an-dr-convention-markdown & an-dr-convention-use-case
    an-dr-convention-html-report --> an-dr-concept-dark-cockpit & an-dr-convention-artifact-layout & an-dr-convention-diagram & an-dr-convention-html-repo-style
    an-dr-convention-layout --> an-dr-convention-artifact-layout & an-dr-convention-documentation
    an-dr-convention-readme --> an-dr-concept-ai-slop & an-dr-concept-evidence-grounding & an-dr-convention-markdown
    an-dr-convention-script --> an-dr-ai-use-user-interface & an-dr-convention-agent-skill-testing
```

<!-- skill-dependencies end -->

</details>

## 🧰 Development

Everyday tasks have one script each in `scripts/`, run from the clone root:

| Command                     | Task                                                                    |
| --------------------------- | ----------------------------------------------------------------------- |
| `python scripts/test.py`    | Run the skill test suites and repository checks; `--all` runs every one |
| `python scripts/package.py` | Build the Agent Plugins release package into `dist/`                    |
| `python scripts/install.py` | Install this clone for the local AI tools                               |
| `python scripts/verify.py`  | Verify that install                                                     |
| `python scripts/graph.py`   | Rebuild the skill dependency graph in this README                       |

Each one only calls the skill script that owns the task, with UTF-8 output so Windows consoles can print its tables, and passes any extra arguments on.

`scripts/test.py` runs `tests/run-all.py`, which discovers skill manifests and invokes each `scripts/tests/run.py`. By default it runs suites affected by uncommitted changes; `python scripts/test.py --all` runs every suite, as CI does. Each suite owns its validators and regression tests; the testing convention's suite discovers `evals/evals.json` files and validates their ZIP fixtures. Missing runners and failed suites produce a nonzero exit code. Fixture scripts are excluded from test discovery.

Skills with scripts keep deterministic tests in `scripts/tests/`. Every skill has behavioral cases in `evals/evals.json` and evaluation intent in `evals/EVAL.md`; repository fixtures, when needed, are ZIP archives under `evals/fixtures/`. See the [testing guide](tests/README.md) for commands and run limits. Syntax-only checks establish parsing coverage, and successful structural checks do not establish that an agent follows a skill.

[GitHub Actions](.github/workflows/checks.yml) runs free checks on pushes and pull requests. CI installs the Agent Skills reference validator, `skills-ref`; local checks report its installation command when it is missing. Agent evaluations consume model usage and run only on explicit request, with declared environments and bounded attempts.

## 🔍 AI disclosure

This repository values transparency about how software is made, and it encourages everyone to disclose AI usage in their repositories. Its own level is 3 (`ASSISTED`) on the [ai-level.dev](https://ai-level.dev) scale: AI wrote functional modules, and a human reviews every change before it enters history. The [AI level convention](skills/conventions/an-dr-convention-ai-level/SKILL.md) defines the levels, and the [assign skill](skills/actions/an-dr-dev-assign-ai-level/SKILL.md) assigns one to any repository, offered whenever a README is written.

## 🙏 Acknowledgements

Ideas adapted from other projects:

| Idea here                                                                                                                                                                                                                  | Source                                                                                                                                                       |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Doubt pass in [an-dr-dev-review](skills/actions/an-dr-dev-review/SKILL.md)                                                                                                                                                 | `doubt-driven-development` in [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills)                                                          |
| Weakening check in [an-dr-dev-review](skills/actions/an-dr-dev-review/SKILL.md)                                                                                                                                            | `constraint-driven-development` in [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills)                                                     |
| Branch notebook in [an-dr-dev-follow-workflow](skills/actions/an-dr-dev-follow-workflow/SKILL.md) and [an-dr-concept-lab-notebook](skills/concepts/an-dr-concept-lab-notebook/SKILL.md)                                    | Howard M. Kanare, *Writing the Laboratory Notebook* (1985), via [Lab journal](https://lispmeister.github.io/deeprecursion/posts/2026-04-15-lab-journal.html) |
| Component principles in [an-dr-concept-clean-components](skills/concepts/an-dr-concept-clean-components/SKILL.md) and [an-dr-architecture-review-components](skills/actions/an-dr-architecture-review-components/SKILL.md) | Robert C. Martin, *Clean Architecture* (2017), Part IV: Component Principles                                                                                 |
| Official-docs rule in [an-dr-dev-implement-code](skills/actions/an-dr-dev-implement-code/SKILL.md)                                                                                                                         | `source-driven-development` in [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills)                                                         |
| Progress file and state file in [an-dr-dev-follow-workflow](skills/actions/an-dr-dev-follow-workflow/SKILL.md)                                                                                                             | [Transparent Agent](https://github.com/an-dr/transparent-agent), format 1                                                                                    |

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md): pull requests target `dev`, and the repository checks must pass.

## 📄 License

[MIT](LICENSE), copyright 2026 Andrei Gramakov.

## 📈 Status

Actively maintained, with automated checks on pushes and pull requests. CI checks scripts and packaging; behavioral reliability requires separately executed agent evaluations.
