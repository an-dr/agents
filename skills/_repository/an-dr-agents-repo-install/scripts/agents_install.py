"""What installing and verifying share: the supported tools, the managed block, and the skill links."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


SELF = Path(__file__).resolve()
BEGIN_MARKER = "<!-- BEGIN agents-install -->"
END_MARKER = "<!-- END agents-install -->"


@dataclass(frozen=True)
class ToolTarget:
    """One tool's user-level instruction file and skills directory."""

    id: str
    name: str
    home: Path
    instructions: Path
    skills_dir: Path | None
    supports_import: bool
    detect_paths: tuple[Path, ...] = ()
    skills_config: Path | None = None

    def is_present(self) -> bool:
        """Whether this tool has an existing configuration or data directory."""
        paths = self.detect_paths or (self.home,)
        return any(path.exists() for path in paths)


def default_agents_root() -> Path:
    """The clone holding this script: <root>/skills/<category>/<skill>/scripts/."""
    return SELF.parent.parent.parent.parent.parent


def resolve_agents_root(requested: str | None) -> Path:
    """Resolve the agents clone root, defaulting to the clone that holds this script."""
    candidate = Path(requested).expanduser() if requested else default_agents_root()
    if not candidate.exists():
        raise FileNotFoundError(f"Agents root '{candidate}' does not exist.")
    root = Path(os.path.abspath(candidate))
    for required in ("AGENTS.md", "skills"):
        if not (root / required).exists():
            raise FileNotFoundError(f"Agents root '{root}' has no '{required}'; point --agents-root at a clone of the agents repository.")
    return root


def tool_targets(only: Sequence[str] | None = None) -> list[ToolTarget]:
    """Describe the supported tools: those in `only`, else those whose home directory exists."""
    home = Path.home()
    all_targets = [
        ToolTarget(
            "antigravity",
            "Antigravity",
            home / ".gemini" / "config",
            home / ".gemini" / "config" / "AGENTS.md",
            home / ".gemini" / "config" / "skills",
            False,
            detect_paths=(
                home / ".gemini" / "config",
                home / ".gemini" / "antigravity",
                home / ".gemini" / "antigravity-cli",
            ),
            skills_config=home / ".gemini" / "config" / "skills.json",
        ),
        ToolTarget("claude", "Claude Code", home / ".claude", home / ".claude" / "CLAUDE.md", home / ".claude" / "skills", True),
        ToolTarget("codex", "Codex", home / ".codex", home / ".codex" / "AGENTS.md", home / ".codex" / "skills", False),
        ToolTarget("copilot", "GitHub Copilot CLI", home / ".copilot", home / ".copilot" / "copilot-instructions.md", home / ".copilot" / "skills", False),
        ToolTarget("deepseek", "DeepSeek Harness", home / ".dsh", home / ".dsh" / "AGENTS.md", home / ".dsh" / "skills", False),
        ToolTarget("gemini", "Gemini CLI", home / ".gemini", home / ".gemini" / "GEMINI.md", None, False),
        ToolTarget("opencode", "opencode", home / ".config" / "opencode", home / ".config" / "opencode" / "AGENTS.md", None, False),
    ]
    if only:
        known = {target.id for target in all_targets}
        unknown = [name for name in only if name not in known]
        if unknown:
            raise ValueError(f"Unknown tool id(s): {', '.join(unknown)}. Known ids: {', '.join(target.id for target in all_targets)}.")
        return [target for target in all_targets if target.id in only]
    return [target for target in all_targets if target.is_present()]


def skill_directories(agents_root: Path) -> list[Path]:
    """Every skill of the clone, one level below a category folder, and those its submodules bring."""
    folders = [*(agents_root / "skills").glob("*/*"), *(agents_root / "external").glob("*/plugins/*/skills/*")]
    return sorted((path for path in folders if (path / "SKILL.md").is_file()), key=lambda path: path.name)


def skill_parent_directories(agents_root: Path) -> list[Path]:
    """Unique parent folders of every skill, for tools that scan declared roots one level deep."""
    return sorted({skill.parent for skill in skill_directories(agents_root)}, key=lambda path: path.as_posix())


def is_under_agents_clone(path: Path | str, agents_root: Path) -> bool:
    """Whether `path` points inside this clone's `skills/` or `external/` trees."""
    roots = tuple(os.path.normcase(os.path.realpath(agents_root / name)) + os.sep for name in ("skills", "external"))
    normalised = os.path.normcase(os.path.realpath(str(path)))
    return any(normalised == root.rstrip("\\/") or normalised.startswith(root) for root in roots)


def read_text(path: Path) -> str:
    """Read a file as UTF-8 without dropping its BOM or its line endings."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return handle.read()


def use_utf8_output() -> None:
    """Print UTF-8 whatever the console code page is; Windows cannot encode the table marks."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def link_target(path: Path) -> Path | None:
    """The target of a directory link, or None for a real directory or a missing path."""
    if not os.path.lexists(path) or not (os.path.isjunction(path) or path.is_symlink()):
        return None
    return Path(os.path.realpath(path))


def same_path(left: Path | str | None, right: Path | str | None) -> bool:
    """Whether two paths name one place, also through a link or a shortened Windows name such as RUNNER~1."""
    if not left or not right:
        return False

    def normalise(path: Path | str) -> str:
        return os.path.normcase(os.path.realpath(str(path))).rstrip("\\/").casefold()

    return normalise(left) == normalise(right)
