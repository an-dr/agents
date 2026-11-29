"""Shared helper for the repository's task scripts: run one script with UTF-8 output and pass its exit code on."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(script: str, *arguments: str) -> int:
    # Windows consoles default to a code page that cannot print the scripts' table marks.
    environment = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run([sys.executable, str(ROOT / script), *arguments], cwd=ROOT, env=environment, check=False).returncode
