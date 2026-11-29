"""Rebuild the skill dependency graph in README.md."""

from __future__ import annotations

import sys

from _task import run


if __name__ == "__main__":
    sys.exit(run("skills/_repository/an-dr-agents-repo-build-dependencies/scripts/build-dependencies.py", "--markdown", "README.md", *sys.argv[1:]))
