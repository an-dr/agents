"""Package the public agents files as an Agent Plugins plugin and write its SHA-256 checksum.

The repository groups skills as skills/<category>/<name>/; Agent Plugins
(https://agent-plugins.org/) finds skills only at skills/<name>/, so the
package flattens the categories and rewrites the Markdown links between skills
to match. Skills that submodules bring are packaged beside the others.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path


SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
CATEGORY = r"(?:actions|concepts|conventions)"
# The repository is not a plugin itself, so the manifest lives with the packaging, not at the root.
MANIFEST = "packaging/agent-plugin/plugin.json"


def release_notes(root: Path, version: str, pre_release: bool = False) -> str:
    """The body of the '## [<version>] - <date>' release of CHANGELOG.md, or of '## [Unreleased]' for a
    pre-release, which has no entry of its own; without the link definitions."""
    changelog = root / "CHANGELOG.md"
    if not changelog.is_file():
        raise ValueError("No CHANGELOG.md at the repository root.")
    lines = changelog.read_text(encoding="utf-8-sig").splitlines()
    heading = "## [Unreleased]" if pre_release else f"## [{version}] - "
    start = next((index + 1 for index, line in enumerate(lines) if line.startswith(heading)), None)
    if start is None:
        raise ValueError(f"CHANGELOG.md has no '{heading}' section." if pre_release else f"CHANGELOG.md has no '{heading}<date>' release.")
    end = next((index for index in range(start, len(lines)) if lines[index].startswith("## ")), len(lines))
    # The reference definitions after the last release belong to the file, not to one release.
    body = "\n".join(line for line in lines[start:end] if not re.match(r"^\[(\d+\.\d+\.\d+|Unreleased)\]: ", line)).strip()
    if not body:
        raise ValueError(f"The {'Unreleased section' if pre_release else version + ' release'} in CHANGELOG.md is empty.")
    return body + "\n"


def packaged_path(relative: str) -> str:
    """skills/<category>/<name>/... becomes skills/<name>/..., and so does a skill from a submodule; other paths stay."""
    parts = relative.split("/")
    if parts[0] == "external":
        return "/".join(parts[4:])
    if len(parts) > 3 and parts[0] == "skills":
        return "/".join(["skills", *parts[2:]])
    return relative


LINK = re.compile(r"\]\((?P<target>[^)#\s:]+)(?P<rest>[^)]*)\)")


def link_excluded(relative: str, text: str, included: set[str], web_base: str) -> str:
    """Point a relative link at a repository file the package leaves out to that file on the web."""
    folder = Path(relative).parent

    def replace(match: re.Match[str]) -> str:
        target = match["target"]
        if match["rest"].startswith(":"):
            return match.group(0)  # an absolute URL such as https://
        resolved = Path(os.path.normpath(folder / target)).as_posix()
        if resolved.startswith("..") or resolved in included or any(name.startswith(resolved.rstrip("/") + "/") for name in included):
            return match.group(0)
        return f"]({web_base}/{resolved}{match['rest']})"

    return LINK.sub(replace, text)


def flatten_links(relative: str, text: str) -> str:
    """Rewrite relative Markdown links for the one folder level the package removes."""
    if relative == "skills/README.md":
        return re.sub(rf"\]\({CATEGORY}/", "](", text)
    if not relative.startswith("skills/"):
        return re.sub(r"\bskills/" + CATEGORY + "/", "skills/", text)
    # From inside a skill: a sibling in any category is one folder up, the root one level nearer.
    text = re.sub(rf"\.\./\.\./{CATEGORY}/", "../", text)
    return text.replace("../../../", "../../")


def package(root: Path, out: Path, tag: str | None) -> Path:
    version_file = root / "VERSION"
    if not version_file.is_file():
        raise ValueError(f"No VERSION file in '{root}'.")
    version = version_file.read_text(encoding="utf-8-sig").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"VERSION '{version}' is not MAJOR.MINOR.PATCH.")
    label = version
    if tag:
        match = re.fullmatch(rf"v{re.escape(version)}(-pre\.[1-9]\d*)?", tag)
        if not match:
            raise ValueError(f"Tag '{tag}' does not match VERSION {version}; expected v{version} or v{version}-pre.<n>.")
        label = tag[1:]
        notes = release_notes(root, version, pre_release=bool(match[1]))
    name = f"agents-{label}"
    required = [root / path for path in ("AGENTS.md", "README.md", "CHANGELOG.md", "VERSION", "LICENSE", "skills/README.md")]
    for path in required:
        if not path.is_file():
            raise ValueError(f"Required package file is missing: {path}")
    skill_files = [path for category in (root / "skills").iterdir() if category.is_dir() and category.name != "_repository" for path in category.rglob("*") if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"]
    outside = [path for path in (root / "external").glob("*/plugins/*/skills/*/**/*") if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"]
    if (root / ".gitmodules").is_file() and not outside:
        raise ValueError("The skills from other repositories are missing; run git submodule update --init.")
    skill_files += outside
    if not (root / MANIFEST).is_file():
        raise ValueError(f"No plugin manifest at {MANIFEST}.")
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8-sig"))
    if manifest.get("$schema") != SCHEMA or not manifest.get("name"):
        raise ValueError(f"{MANIFEST} needs \"$schema\": \"{SCHEMA}\" and a name.")
    # VERSION owns the version: the packaged manifest carries it, the source manifest does not.
    manifest["version"] = label
    destinations: dict[str, Path] = {}
    for path in skill_files:
        destination = packaged_path(path.relative_to(root).as_posix())
        if destination in destinations:
            raise ValueError(f"Two skills share a folder name and would collide in the package: {destination}")
        destinations[destination] = path
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{name}.zip"
    descriptor, temporary = tempfile.mkstemp(prefix=f".{name}-", suffix=".zip", dir=out)
    os.close(descriptor)
    try:
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(f"{name}/plugin.json", json.dumps(manifest, indent=2) + "\n")
            included = {path.relative_to(root).as_posix() for path in required + skill_files}
            repository = str(manifest.get("repository") or "").rstrip("/")
            web_base = f"{repository}/blob/{tag or 'main'}" if repository else ""
            for path in sorted(required + skill_files):
                relative = path.relative_to(root).as_posix()
                target_name = f"{name}/{packaged_path(relative)}"
                if path.suffix == ".md":
                    text = path.read_text(encoding="utf-8-sig")
                    if web_base:
                        text = link_excluded(relative, text, included, web_base)
                    archive.writestr(target_name, flatten_links(relative, text))
                else:
                    archive.write(path, target_name)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    if tag:
        # The release workflow publishes this file as the GitHub release notes.
        (out / "release-notes.md").write_text(notes, encoding="utf-8")
    (out / "SHA256SUMS").write_text(f"{digest}  {target.name}", encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", "-Root", type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument("--out-directory", "-OutDirectory", type=Path, default=Path(tempfile.gettempdir()) / "agents-release")
    parser.add_argument("--tag", "-Tag")
    args = parser.parse_args()
    try:
        print(package(args.root.resolve(), args.out_directory.resolve(), args.tag))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
