"""Build the Agent Plugins release package into dist/; extra arguments such as --tag go to package.py."""

from __future__ import annotations

import sys

from _task import run


if __name__ == "__main__":
    sys.exit(run("skills/_repository/an-dr-agents-repo-build-release/scripts/package.py", "--out-directory", "dist", *sys.argv[1:]))
