"""Report a running flow through the official transparent-agent skill.

The state kept by an-dr-ai-use-wip-data is the source. This module says what
that state means as a task, a plan, and questions, and the skill's own script
writes it by the Transparent Agent standard
(https://github.com/an-dr/transparent-agent). The result is local, excluded
from git, and never read back for a decision.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path


FILE = ".transparent-agent/progress.json"
EXTENSION_FILE = ".transparent-agent/progress.an-dr-agents.json"
PAGE = "tmp-agent-progress.html"
TEXT_LIMIT = 200
EXTENSION = "an-dr-agents"

# The parts of the common path around the build iterations, by stage.
BEFORE = {"INTAKE": "Request", "DESIGN": "Design", "SPLIT": "Plan"}
STEPS = {
    "BRANCH": "Create the work branch",
    "DOCS": "Write the documentation",
    "BUILD": "Implement",
    "VERIFY": "Verify",
    "COMMIT": "Commit",
}
VIBE_PARTS = {"BUILD": "Implement", "VERIFY": "Verify", "COMMIT": "Commit"}

# The stage in which the user gives each approval, and what it asks of them.
APPROVALS = {
    ("Supervised", "INTAKE"): ("scope-approved", "approve the scope"),
    ("Spec", "DESIGN"): ("design-approved", "approve the design"),
    ("Supervised", "DESIGN"): ("design-approved", "approve the design"),
    ("Supervised", "SPLIT"): ("plan-approved", "approve the plan"),
    ("Supervised", "VERIFY"): ("step-approved", "approve this build iteration"),
    ("Spec", "SUMMARY"): ("result-approved", "approve the result"),
    ("Supervised", "SUMMARY"): ("result-approved", "approve the result"),
    ("Vibe", "HANDOVER"): ("result-approved", "approve the result"),
}


class ProgressFileError(Exception):
    """The work cannot be reported; the flow itself goes on."""


def pending_approval(state: dict, flow: str) -> str | None:
    """What the user must approve before the current stage ends, or None."""
    gate, request = APPROVALS.get((flow, state.get("phase")), (None, None))
    for approval in state.get("approvals") or []:
        if approval.get("gate") == gate and (
            gate != "step-approved" or approval.get("incrementId") == state.get("currentIncrementId")
        ):
            return None
    return request


def one_line(value: object) -> str:
    # A leading hyphen would make the text an option of the command that takes it.
    return " ".join(str(value or "").split()).lstrip("- ")


def lines(value: object) -> list[str]:
    values = value if isinstance(value, list) else [value]
    return [text for text in map(one_line, values) if text]


def first_sentence(value: object) -> str:
    text = one_line(value[0] if isinstance(value, list) and value else value)
    return shorten(re.split(r"(?<=[.!?]) (?=[A-Z])", text, maxsplit=1)[0])


def shorten(text: str) -> str:
    if len(text) > TEXT_LIMIT:
        text = text[:TEXT_LIMIT].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return text


def build_plan(state: dict) -> list[dict]:
    phase = state.get("phase")
    approved = pending_approval(state, state["flow"]) is None
    if state["flow"] == "Vibe":
        parts = [*VIBE_PARTS.values(), "Approval", "Handover"]
        current = VIBE_PARTS.get(phase, "Handover" if approved else "Approval")
        position = parts.index(current)
        return [
            {"name": name, "state": "done" if index < position else "current" if index == position else "next"}
            for index, name in enumerate(parts)
        ]

    stages = list(BEFORE)
    position = stages.index(phase) if phase in BEFORE else len(stages)
    plan = [
        {"name": BEFORE[name], "state": "done" if index < position else "current" if index == position else "next"}
        for index, name in enumerate(stages)
    ]
    increments = state.get("increments") or []
    # BRANCH comes before the first iteration is started, so it counts towards it.
    unfinished = [item for item in increments if item.get("status") != "completed"]
    active = state.get("currentIncrementId") or (unfinished[0].get("id") if unfinished else None)
    for item in increments:
        status = "next"
        if item.get("status") == "completed":
            status = "done"
        elif phase in STEPS and item.get("id") == active:
            status = "current"
        plan.append({"name": one_line(item.get("scope")) or f"Build iteration {item.get('number')}", "state": status})
    if not increments:
        plan.append({"name": "Build iterations", "state": "next"})
    plan.append({"name": "Approval", "state": {"SUMMARY": "current", "HANDOVER": "done"}.get(phase, "next")})
    plan.append({"name": "Handover", "state": "current" if phase == "HANDOVER" else "next"})
    return plan


def build_progress(state: dict) -> dict:
    """What the progress file must say, in its own field names."""
    requirements = state.get("requirements") or {}
    handoff = state.get("handoff") or {}
    questions = [item.get("text") for item in state.get("questions") or [] if item.get("status") == "open"]
    approval = pending_approval(state, state["flow"])
    waiting = lines(questions) or ([approval.capitalize()] if approval else [])
    progress = {
        "task": first_sentence(requirements.get("goal"))
        or first_sentence(handoff.get("goal"))
        or "Goal not recorded yet",
        "doneWhen": first_sentence(requirements.get("done")),
        "state": "waiting" if waiting else "working",
        "plan": build_plan(state),
        "step": None if state["flow"] == "Vibe" else STEPS.get(state.get("phase")),
        "waitingFor": waiting,
        "decisions": lines(handoff.get("decisions")),
    }
    return {name: value for name, value in progress.items() if value}


def extension_items(state: dict) -> list[dict]:
    """What a flow adds to the standard: its name, next steps, approvals given, and page."""
    handoff = state.get("handoff") or {}
    items = [("Flow", state["flow"])]
    items += [("Next", text) for text in lines(handoff.get("next"))]
    items += [("Approved", one_line(item.get("gate")).removesuffix("-approved")) for item in state.get("approvals") or []]
    items.append(("Page", PAGE))
    return [{"label": label, "text": shorten(text)} for label, text in items]


class Reporter:
    """The script of the transparent-agent skill, reached through its folder."""

    def __init__(self, folder: Path, root: Path) -> None:
        self.script = folder / "scripts" / "transparent_agent.py"
        self.root = root

    def call(self, command: str, *arguments: str) -> None:
        result = subprocess.run(
            [sys.executable, str(self.script), command, *arguments, "--workspace", str(self.root)],
            capture_output=True, encoding="utf-8", errors="replace", check=False,
        )
        if result.returncode != 0:
            raise ProgressFileError(result.stderr.strip() or f"transparent-agent {command} exited {result.returncode}.")


def read_own(path: Path) -> dict | None:
    """The file this controller wrote earlier, or None when there is no file."""
    if not path.exists():
        return None
    try:
        progress = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        progress = None
    if not isinstance(progress, dict) or EXTENSION not in progress.get("extensions", []):
        raise ProgressFileError(f"{FILE} describes other work and was left unchanged; delete it once that work is over.")
    return progress


def reported_flow(root: Path) -> str | None:
    """The flow last shown to the user, or None when none was."""
    path = root / EXTENSION_FILE
    items = json.loads(path.read_text(encoding="utf-8")).get("items") or [] if path.is_file() else []
    return next((item["text"] for item in items if isinstance(item, dict) and item.get("label") == "Flow"), None)


def exclude_from_git(root: Path, entry: str) -> None:
    """Keep a local file out of history without touching the host's .gitignore."""
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--git-path", "info/exclude"], capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise OSError(result.stderr.strip() or "git cannot find its exclude file.")
    path = root / result.stdout.strip()
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    if entry in text.splitlines():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="") as stream:
        stream.write(("" if not text or text.endswith("\n") else os.linesep) + entry + os.linesep)


def update(root: Path, state: dict | None, skill: Path) -> None:
    """Report a running flow; end the report when none runs."""
    reporter = Reporter(skill, root)
    if state is None or state.get("finishedAt"):
        try:
            if read_own(root / FILE) is not None:
                reporter.call("finish")
        except ProgressFileError:
            pass
        return

    if not (root / EXTENSION_FILE).is_file():
        return  # the state is in an older place until its next change, so no report could be told to be this flow's
    old = read_own(root / FILE)
    new = build_progress(state)
    if reported_flow(root) not in (None, state["flow"]):
        old = None  # another flow's report, so this one starts afresh
    plan = plan_arguments(new["plan"])
    facts = ["--task", new["task"], *plan]
    for option, name in (("--done-when", "doneWhen"), ("--step", "step")):
        facts += [option, new[name]] if name in new else []
    if old is None:
        # Every flow's instructions already lead to its progress, and its clean-tree
        # checks would trip over a changed AGENTS.md. Replacing is safe: the file
        # is this flow's own, or there is none.
        reporter.call("start", *facts, "--no-section", "--replace")
    elif new["state"] == "working" or any(old.get(name) != new.get(name) for name in ("task", "doneWhen", "plan", "step")):
        reporter.call("update", *facts)
    if (old or {}).get("decisions", []) != new.get("decisions", []):
        reporter.call("decide", "--replace", *new.get("decisions", []))
    extend(reporter, state)
    if new["state"] == "waiting":
        reporter.call("wait", *new["waitingFor"])


def plan_arguments(plan: list[dict]) -> list[str]:
    """The plan as the script takes it: what is done, then what is left, the current part first."""
    names = {state: [part["name"] for part in plan if part["state"] == state] for state in ("done", "current", "next")}
    return ["--done", *names["done"], "--plan", *names["current"], *names["next"]]


def extend(reporter: Reporter, state: dict) -> None:
    """Show the flow's own lines, in the state file."""
    path = reporter.root / EXTENSION_FILE
    items = extension_items(state)
    listed = EXTENSION in json.loads((reporter.root / FILE).read_text(encoding="utf-8")).get("extensions", [])
    if listed and json.loads(path.read_text(encoding="utf-8")).get("items") == items:
        return
    labelled = [argument for item in items for argument in ("--labelled", item["label"], item["text"])]
    reporter.call("extend", EXTENSION, *labelled)
