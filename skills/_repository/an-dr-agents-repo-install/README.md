# an-dr-agents-repo-install

Installs this clone globally for local AI tools — Antigravity, Claude Code, Codex, Copilot CLI, DeepSeek Harness, Gemini CLI, and opencode — so every repository can use its policy and skills.

## When it runs

When you want the workflow machine-wide, or to move, update, verify, or remove a global install. Re-run it after adding a skill or moving the clone.

## How it works

```mermaid
flowchart LR
  C[This clone] --> B[Managed block in each tool's user instruction file]
  C --> J[Junction or symlink per skill in each tool's skills folder]
  B --> P[Policy engages only in opted-in repositories]
```

- **Instruction block.** Points each tool at this clone's `AGENTS.md`. The policy engages only when a repository references it, has `.transparent-agent/progress.an-dr-agents.json`, or you name a flow (Vibe, Spec, Supervised) or a skill, so scratch folders stay free of workflow.
- **Skill links & config.** A junction on Windows, a symlink elsewhere (no elevation needed); for Antigravity, skill parent roots are written to `~/.gemini/config/skills.json` because Antigravity's scanner skips Windows junctions. `git pull` with `git submodule update --init` updates every tool at once.
- **Dependencies included.** Skills from other repositories that these skills need are pinned as submodules. The installer fetches the missing ones and links them too.
- **Safe to repeat.** It edits only between its markers and replaces only links it recognises. A conflicting real directory stops it until you decide.
- **Verify.** `verify-agents.py` checks the clone, every block, and every link, and prints a table. It proves the files, not that a tool loaded them.

## What you get

Every supported tool pointed at one clone, with a verification table.

## What you decide

Which tools to configure, and what to do with a conflicting directory.

## Related skills

- [an-dr-agents-repo-verify-installation](../an-dr-agents-repo-verify-installation/README.md) — when a tool still ignores the policy.
