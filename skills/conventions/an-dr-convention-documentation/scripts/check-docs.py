"""Check a repository's docs folder against the documentation convention."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote


# Fixed names per folder; a page may also be a folder of the same name.
ALLOWED = {
    "docs": {"index", "user-guide", "developer-guide"},
    "docs/developer-guide": {"index", "roadmap", "techdebt", "use-cases", "architecture", "design", "contributing"},
    "docs/developer-guide/architecture": {"index", "structure", "concepts", "runtime", "adr"},
}
README_ATTACHMENTS = "docs/README/"
NAME = re.compile(r"[a-z0-9]+(?:[-.][a-z0-9]+)*")
ADR = re.compile(r"ADR-(?:[A-Z][A-Z0-9]*-)?\d{3,}-[a-z0-9-]+")
ENDED = re.compile(r"^>? ?(?:superseded\b|(?:cancelled|rejected):)", re.IGNORECASE | re.MULTILINE)
REASON = re.compile(r"^>? ?(?:cancelled|rejected):[ \t]*\S", re.IGNORECASE | re.MULTILINE)
SUCCESSOR = re.compile(r"\bsuperseded by \[[^\]]*\]\([^)\s]*ADR-[^)\s]*\.md\)", re.IGNORECASE)
PARTLY = re.compile(r"\b(?:partly|partially) supersede|\bsupersede[sd]? (?:in part|partly|partially)\b|\bsupersedes (?:the|a) [^.\n]*\bpart of\b", re.IGNORECASE)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,}).*?^ {0,3}\1[`~]*[ \t]*$", re.MULTILINE | re.DOTALL)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
CODE = re.compile(r"(`+)(?!`).+?(?<!`)\1(?!`)")
LINK = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^\s()]+(?:\([^\s()]*\)[^\s()]*)*))(?:\s+[\"'(][^\n]*?)?\s*\)")
DEFINITION = re.compile(r"^ {0,3}\[[^\]\n]+\]:\s*(?:<([^>\n]+)>|(\S+))", re.MULTILINE)
EXTERNAL = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//")
HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$", re.MULTILINE)
ANCHOR = re.compile(r"<[^>]*\b(?:id|name)=[\"']([^\"']+)")


def files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "docs"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    if result.returncode:
        raise ValueError(f"Not a git repository: {root}")
    # An index may still list a page that was just deleted or moved.
    return sorted({path for path in result.stdout.split("\0") if path and (root / path).is_file()})


def links(text: str) -> list[tuple[str, str]]:
    """Relative link targets, each with its anchor."""
    prose = CODE.sub("", COMMENT.sub("", FENCE.sub("", text)))
    targets = [bracketed or plain for pattern in (LINK, DEFINITION) for bracketed, plain in pattern.findall(prose)]
    found = []
    for target in targets:
        if not EXTERNAL.match(target):
            path, _, anchor = target.partition("#")
            found.append((unquote(path.split("?")[0]), unquote(anchor)))
    return found


def anchors(text: str) -> set[str]:
    """The anchors GitHub gives the headings of a page, and those written as HTML."""
    prose = COMMENT.sub("", FENCE.sub("", text))
    found = set(ANCHOR.findall(prose))
    for heading in HEADING.findall(prose):
        # The text a reader sees: a link's label, without emphasis marks.
        shown = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
        slug = re.sub(r"[^\w\- ]", "", shown.lower()).replace(" ", "-")
        name, repeat = slug, 0
        while name in found:
            repeat += 1
            name = f"{slug}-{repeat}"
        found.add(name)
    return found


def has_content(text: str) -> bool:
    lines = COMMENT.sub("", text).splitlines()
    return any(line.strip() and not line.lstrip().startswith("#") for line in lines)


def misplaced(pages: list[str]) -> list[tuple[str, str, str]]:
    found = {}
    for page in pages:
        parts = PurePosixPath(page).parts
        for depth in range(1, len(parts)):
            folder, name = "/".join(parts[:depth]), parts[depth]
            stem = name.removesuffix(".md")
            path = f"{folder}/{name}" + ("" if depth == len(parts) - 1 else "/")
            if folder in ALLOWED and stem not in ALLOWED[folder]:
                found[path] = ("place", path, f"{folder}/ holds only: {', '.join(sorted(ALLOWED[folder]))}.")
                break
            if not NAME.fullmatch(stem) and not ADR.fullmatch(stem):
                found[path] = ("name", path, "Names are lowercase kebab-case.")
                break
    return list(found.values())


def is_decisions(folder: str) -> bool:
    """The folders of numbered ADRs, whose file names are their list."""
    return folder.endswith(("/adr", "/adr/archived"))


def decision_state(page: str, text: str) -> list[tuple[str, str, str]]:
    """An ADR that applies is in adr/, any other in adr/archived/ with its successor or reason."""
    path = PurePosixPath(page)
    if not is_decisions(path.parent.as_posix()) or not ADR.fullmatch(path.stem):
        return []
    status = re.split(r"^## ", text, maxsplit=1, flags=re.MULTILINE)[0].partition("\n")[2]
    if PARTLY.search(status):
        return [("adr", page, "An ADR is superseded whole; the successor restates what still holds.")]
    if path.parent.name == "archived":
        explained = SUCCESSOR.search(status) or REASON.search(status)
        return [] if explained else [("adr", page, "An archived ADR says why: `Superseded by [ADR-NNN](...)`, `Cancelled: <reason>`, or `Rejected: <reason>`.")]
    return [("adr", page, "An ADR that no longer applies belongs in archived/.")] if ENDED.search(status) else []


def misplaced_attachments(tracked: list[str]) -> list[tuple[str, str, str]]:
    """Every file that is not a page sits in the folder named after its document."""
    found = []
    for file in tracked:
        path = PurePosixPath(file)
        # Dot files such as .nojekyll configure tools; no document shows them.
        if path.suffix == ".md" or file.startswith(README_ATTACHMENTS) or any(part.startswith(".") for part in path.parts):
            continue
        if not any(f"{parent.as_posix()}.md" in tracked for parent in path.parents):
            found.append(("attachment", file, "Attachments of <name>.md live in <name>/ beside it; those of the root README.md in docs/README/."))
    return found


def without_index(pages: list[str]) -> list[tuple[str, str, str]]:
    """The two guides and every folder of the developer guide except the ADRs are entered through an index."""
    needed = {"docs"}
    for page in pages:
        for parent in PurePosixPath(page).parents:
            folder = parent.as_posix()
            if folder == "docs/user-guide" or (f"{folder}/".startswith("docs/developer-guide/") and not is_decisions(folder)):
                needed.add(folder)
    return [("index", f"{folder}/index.md", "The folder has no index.md.") for folder in sorted(needed) if f"{folder}/index.md" not in pages]


def findings(root: Path) -> list[tuple[str, str, str]]:
    tracked = files(root)
    pages = [path for path in tracked if path.endswith(".md") and not path.startswith(README_ATTACHMENTS)]
    found = misplaced_attachments(tracked)
    if not pages:
        return found
    found += without_index(pages) + misplaced(pages)
    listed: dict[str, set[str]] = {}
    for page in pages:
        text = (root / page).read_text(encoding="utf-8-sig", errors="replace")
        if not has_content(text):
            found.append(("empty", page, "The page has no content."))
        found += decision_state(page, text)
        for target, anchor in dict.fromkeys(links(text)):
            if not target:
                path = root / page
            else:
                path = root / target.lstrip("/") if target.startswith("/") else (root / page).parent / target
            if not path.exists():
                missing = ("link", page, f"`{target}` does not exist.")
                if missing not in found:
                    found.append(missing)
                continue
            if anchor and path.suffix == ".md" and anchor not in anchors(path.read_text(encoding="utf-8-sig", errors="replace")):
                found.append(("link", page, f"`{target}#{anchor}` names no heading."))
            resolved = path.resolve()
            if PurePosixPath(page).name == "index.md" and resolved.is_relative_to(root):
                listed.setdefault(PurePosixPath(page).parent.as_posix(), set()).add(resolved.relative_to(root).as_posix())
    for page in pages:
        if page == "docs/index.md":
            continue
        path = PurePosixPath(page)
        # A link to a folder leads to its index, or to its files where it has none.
        folder = path.parent.as_posix()
        entries = {page, folder} if path.name == "index.md" or f"{folder}/index.md" not in pages else {page}
        if folder.endswith("/adr/archived"):
            entries.add(path.parent.parent.as_posix())
        if not any(entries & listed.get(parent.as_posix(), set()) for parent in path.parents):
            found.append(("unlisted", page, "No index.md in its folder or above links to it."))
    return found


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", "-Path", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        root = args.path.resolve(strict=True)
        problems = findings(root)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    if not problems:
        print(f"Documentation check passed: {root}")
        return 0
    print("| Rule | Path | Detail |\n| --- | --- | --- |")
    for rule, path, detail in problems:
        print(f"| {rule} | `{path}` | {detail} |")
    print(f"{len(problems)} finding(s).")
    return 1


if __name__ == "__main__":
    sys.exit(main())
