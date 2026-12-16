"""Derive .transparent-agent/progress.json from the workflow state.

The file follows the Transparent Agent standard, format 1
(https://github.com/an-dr/transparent-agent), so any tool that reads the
standard shows a running flow. The state kept by an-dr-ai-use-wip-data is the
source: this file is local, excluded from git, and never read back for a
decision.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


FILE = ".transparent-agent/progress.json"
PAGE = "tmp-agent-progress.html"
FLOWS = ("Vibe", "Spec", "Supervised")
TEXT_LIMIT = 200
NOTES_SHOWN = 3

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
    """The progress file belongs to other work, so it is left as it is."""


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
    return " ".join(str(value or "").split())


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
    requirements = state.get("requirements") or {}
    handoff = state.get("handoff") or {}
    questions = [item.get("text") for item in state.get("questions") or [] if item.get("status") == "open"]
    approval = pending_approval(state, state["flow"])
    waiting = lines(questions) or ([approval.capitalize()] if approval else [])
    progress = {
        "format": 1,
        "task": first_sentence(requirements.get("goal"))
        or first_sentence(handoff.get("goal"))
        or "Goal not recorded yet",
        "doneWhen": first_sentence(requirements.get("done")),
        "state": "waiting" if waiting else "working",
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "startedAt": state.get("createdAt"),
        "workflow": state["flow"],
        "plan": build_plan(state),
        "step": None if state["flow"] == "Vibe" else STEPS.get(state.get("phase")),
        "waitingFor": waiting,
        "decisions": lines(handoff.get("decisions")),
        "details": PAGE,
    }
    return {name: value for name, value in progress.items() if value}


def extension_items(state: dict) -> list[str]:
    """What the state shows any reader beside the progress file, which holds the rest."""
    handoff = state.get("handoff") or {}
    items = [f"Next: {text}" for text in lines(handoff.get("next"))]
    items += [f"Approved: {one_line(approval.get('gate')).removesuffix('-approved')}" for approval in state.get("approvals") or []]
    items += [
        f"Notebook, {one_line(entry.get('kind'))}: {one_line(entry.get('text'))}"
        for entry in (state.get("notebook") or [])[-NOTES_SHOWN:]
    ]
    return [shorten(item) for item in items]


def read_own(path: Path) -> dict | None:
    """The file this controller wrote earlier, or None when there is no file."""
    if not path.exists():
        return None
    try:
        progress = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        progress = None
    if not isinstance(progress, dict) or progress.get("workflow") not in FLOWS or progress.get("details") != PAGE:
        raise ProgressFileError(f"{FILE} describes other work and was left unchanged; delete it once that work is over.")
    return progress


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


def replace_file(source: Path, target: Path) -> None:
    # Windows refuses to replace a file while a reader or a scanner holds it.
    for attempt in range(10):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.1)


def update(root: Path, state: dict | None) -> None:
    """Write the file for a running flow; remove it when none runs."""
    path = root / FILE
    if state is None or state.get("finishedAt"):
        try:
            if read_own(path) is None:
                return
        except ProgressFileError:
            return
        path.unlink()
        if not any(path.parent.iterdir()):
            path.parent.rmdir()
        return

    old = read_own(path)
    progress = build_progress(state)
    # The standard's own script may name the agent in the same flow's file.
    if old and old.get("startedAt") == progress.get("startedAt"):
        progress.update({"agent": old["agent"]} if old.get("agent") else {})
    exclude_from_git(root, f"/{FILE}")
    path.parent.mkdir(exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        replace_file(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
