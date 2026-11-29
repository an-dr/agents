"""Verify the local install of this clone; extra arguments go to verify-agents.py."""

from __future__ import annotations

import sys

from _task import run


if __name__ == "__main__":
    sys.exit(run("skills/_repository/an-dr-agents-repo-install/scripts/verify-agents.py", *sys.argv[1:]))
