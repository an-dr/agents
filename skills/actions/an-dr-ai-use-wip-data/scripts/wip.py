"""Read and write registered sections of the state of the work in progress.

The state is an extension file of the Transparent Agent standard
(https://github.com/an-dr/transparent-agent): `title` and `items` are for any
reader of the standard, `keep` makes it outlive the work, and the rest is ours.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


FILE = ".transparent-agent/extensions/an-dr-agents.json"
# Where the state lived before. It is read from there and moved by the next write.
OLD_FILE = "tmp-agent-wip.json"


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def root_path(argument: Path | None) -> Path:
    if argument:
        return argument.resolve()
    result = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    if result.returncode or not result.stdout.strip():
        raise ValueError("Run inside a git repository or pass --root.")
    return Path(result.stdout.strip()).resolve()


def read_data(file: Path) -> dict:
    if not file.exists():
        return {"schemaVersion": 1, "sections": {}}
    data = load_json(file)
    if not isinstance(data, dict) or data.get("schemaVersion") != 1:
        raise ValueError(f"Unsupported {file.name} schema version '{data.get('schemaVersion') if isinstance(data, dict) else None}'.")
    if not isinstance(data.get("sections"), dict):
        raise ValueError(f"{file.name} sections must be an object.")
    return data


def state_file(root: Path) -> Path:
    """Where the state is now, or where the first write puts it."""
    file, old = root / FILE, root / OLD_FILE
    return old if old.is_file() and not file.exists() else file


def replace_file(source: str, target: Path) -> None:
    # Windows refuses to replace a file while a reader or a scanner holds it.
    for attempt in range(10):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.1)


def remove_data(root: Path) -> None:
    (root / OLD_FILE).unlink(missing_ok=True)
    file = root / FILE
    file.unlink(missing_ok=True)
    for folder in (file.parent, file.parent.parent):
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def write_data(root: Path, sections: dict, items: list[str]) -> None:
    file = root / FILE
    data = {"title": "an-dr agents", "items": items, "keep": True, "schemaVersion": 1, "sections": sections}
    file.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".tmp-agent-wip-", suffix=".json", dir=file.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        replace_file(temporary, file)
        (root / OLD_FILE).unlink(missing_ok=True)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def operate(args: argparse.Namespace) -> str | None:
    root = root_path(args.root)
    file = state_file(root)
    if args.command == "path":
        return str(file)
    register = load_json(Path(__file__).resolve().parent / "sections.json")
    if not args.section:
        raise ValueError(f"--section is required for {args.command}.")
    if args.section not in register:
        raise ValueError(f"Unknown section '{args.section}'; the register knows: {', '.join(register)}.")
    entry = register[args.section]
    if args.command == "get":
        if not args.reader:
            raise ValueError("--reader is required for get: the skill that reads.")
        if args.reader == entry["owner"]:
            allowed = entry["fields"]
        elif args.reader in entry["readers"]:
            allowed = entry["readers"][args.reader]
        else:
            raise ValueError(f"{args.reader} may not read section '{args.section}'.")
        if args.field and args.field not in allowed:
            raise ValueError(f"{args.reader} may not read '{args.section}.{args.field}'; it may read: {', '.join(allowed)}.")
        if not args.field and args.reader != entry["owner"]:
            raise ValueError(f"{args.reader} reads named fields of '{args.section}' only: {', '.join(allowed)}.")
        value = read_data(file)["sections"].get(args.section)
        if args.field:
            value = value.get(args.field) if isinstance(value, dict) else None
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if args.owner != entry["owner"]:
        raise ValueError(f"Section '{args.section}' belongs to {entry['owner']}; '{args.owner}' may not write it.")
    if args.command == "set":
        if not args.json_path:
            raise ValueError("--json-path is required for set: a file holding the section as JSON.")
        value = load_json(args.json_path)
        if not isinstance(value, dict):
            raise ValueError("A section must be a JSON object.")
        unknown = sorted(set(value) - set(entry["fields"]))
        if unknown:
            raise ValueError(f"Section '{args.section}' has no field(s) {', '.join(unknown)}; add them to the register first.")
        data = read_data(file)
        data["sections"][args.section] = value
        items = data.get("items", []) if args.items is None else args.items
        write_data(root, data["sections"], items)
    elif args.command == "remove":
        data = read_data(file)
        data["sections"].pop(args.section, None)
        if data["sections"]:
            write_data(root, data["sections"], data.get("items", []))
        else:
            remove_data(root)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("get", "set", "remove", "path"))
    parser.add_argument("--section", "-Section")
    parser.add_argument("--field", "-Field")
    parser.add_argument("--owner", "-Owner")
    parser.add_argument("--reader", "-Reader")
    parser.add_argument("--json-path", "-JsonPath", type=Path)
    parser.add_argument("--items", "-Items", nargs="*", help="with set: lines that any reader of the standard can show")
    parser.add_argument("--root", "-Root", type=Path)
    args = parser.parse_args()
    try:
        output = operate(args)
        if output is not None:
            print(output)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
