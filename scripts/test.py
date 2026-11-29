"""Run the skill test suites and repository checks; extra arguments such as --all go to tests/run-all.py."""

from __future__ import annotations

import sys

from _task import run


if __name__ == "__main__":
    sys.exit(run("tests/run-all.py", *sys.argv[1:]))
