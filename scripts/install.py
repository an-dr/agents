"""Install this clone for the local AI tools; extra arguments go to install-agents.py."""

from __future__ import annotations

import sys

from _task import run


if __name__ == "__main__":
    sys.exit(run("skills/_repository/an-dr-agents-repo-install/scripts/install-agents.py", *sys.argv[1:]))
