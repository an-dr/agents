"""Report a running flow through the official transparent-agent skill.

The state kept by an-dr-ai-use-wip-data is the source, the concrete `plan`
included. The workflow's high-level flow and build-iteration progress go into
the `an-dr-agents` extension. The result is local, excluded from git, and never
read back for a decision.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import work_plan
from work_plan import one_line


FILE = ".transparent-agent/progress.json"
EXTENSION_FILE = ".transparent-agent/progress.an-dr-agents.json"
# How many of the latest notebook entries and steps are shown.
TAIL = 8
EXTENSION = "an-dr-agents"
MIN_SPEC_VERSION = (1, 0, 0)
SPEC_VERSION_PATTERN = re.compile(r'spec-version:\s*"?(\d+)\.(\d+)\.(\d+)"?')

# The parts of the common path around the build iterations, by stage.
BEFORE = {"INTAKE": "Request", "DESIGN": "Design", "SPLIT": "Plan"}
STEPS = {
    "BRANCH": "Create the work branch",
    "DOCS": "Write the documentation",
    "BUILD": "Implement",
    "VERIFY": "Verify",
    "COMMIT": "Commit",
}
STEP_STATUS = {
    "BRANCH": "Setup",
    "DOCS": "Documentation",
    "BUILD": "Implementation",
    "VERIFY": "Review",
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


def asked_of_user(state: dict) -> list[str]:
    """What the user must settle in this stage: the open questions, else its approval."""
    questions = [item.get("text") for item in state.get("questions") or [] if item.get("status") == "open"]
    approval = pending_approval(state, state["flow"])
    return lines(questions) or ([approval.capitalize()] if approval else [])


def waiting_for(state: dict) -> list[str]:
    """The same, once the agent has put it to the user; until then it is still working."""
    return asked_of_user(state) if state.get("presented") else []


def lines(value: object) -> list[str]:
    values = value if isinstance(value, list) else [value]
    return [text for text in map(one_line, values) if text]


def whole(value: object) -> str:
    """All of it: an agent that takes the work over reads nothing else."""
    return " ".join(lines(value))


def conditions(value: object) -> str | list[str] | None:
    """One condition as a line, several as a list, the way transparent-agent keeps them."""
    found = lines(value)
    return found if len(found) > 1 else "".join(found) or None


def build_flow(state: dict) -> list[dict]:
    """The high-level workflow lifecycle stages for the `an-dr-agents` extension."""
    phase = state.get("phase")
    finished = bool(state.get("finishedAt"))
    waiting = False if finished else bool(waiting_for(state))
    if state["flow"] == "Vibe":
        parts = [*VIBE_PARTS.values(), "Approval", "Handover"]
        if finished:
            return [{"name": name, "state": "done"} for name in parts]
        approved = pending_approval(state, "Vibe") is None
        current = VIBE_PARTS.get(phase, "Handover" if approved else "Approval")
        position = parts.index(current)
        steps = [
            {"name": name, "state": "done" if index < position else "current" if index == position else "next"}
            for index, name in enumerate(parts)
        ]
        if waiting:
            steps[position]["status"] = "Waiting"
        return steps

    parts = ["Request", "Design", "Plan", "Build", "Approval", "Handover"]
    if finished:
        return [{"name": name, "state": "done"} for name in parts]
    if phase in BEFORE:
        current = BEFORE[phase]
    elif phase in STEPS:
        current = "Build"
    elif phase == "SUMMARY":
        current = "Approval"
    else:
        current = "Handover"
    position = parts.index(current)
    steps = [
        {"name": name, "state": "done" if index < position else "current" if index == position else "next"}
        for index, name in enumerate(parts)
    ]
    if waiting:
        steps[position]["status"] = "Waiting"
    elif phase in STEP_STATUS:
        steps[position]["status"] = STEP_STATUS[phase]
    return steps


def build_progress(state: dict) -> dict:
    """What the progress file must say."""
    requirements = state.get("requirements") or {}
    handoff = state.get("handoff") or {}
    waiting = waiting_for(state)
    step = work_plan.current(state) or {}
    progress = {
        "task": whole(requirements.get("goal"))
        or whole(handoff.get("goal"))
        or "Goal not recorded yet",
        "doneWhen": conditions(requirements.get("done")),
        "state": "waiting" if waiting else "working",
        "waitingFor": waiting,
        # The standard lists what the agent chose without the user; what was
        # settled with them stays in the handoff.
        "decisions": lines(handoff.get("ownDecisions")),
        "plan": [{name: part[name] for name in ("name", "state", "status") if name in part} for part in state.get("plan") or []],
        "step": step.get("text"),
    }
    return {name: value for name, value in progress.items() if value}


def extension_items(state: dict) -> list[dict]:
    """What a flow adds: its stages, build-iteration progress, and the lines that have no place in the standard's own fields."""
    handoff = state.get("handoff") or {}
    items: list[dict] = [{"kind": "flow", "label": state["flow"], "steps": build_flow(state)}]
    increments = state.get("increments") or []
    if increments:
        done = sum(1 for item in increments if item.get("status") == "completed")
        active = next(
            (item for item in increments if item.get("id") == state.get("currentIncrementId")),
            None,
        )
        progress_item: dict = {"kind": "progress", "label": "Build iterations", "done": done, "total": len(increments)}
        if active is not None and one_line(active.get("scope")):
            progress_item["text"] = one_line(active.get("scope"))
        items.append(progress_item)
    branch = one_line(state.get("featureBranch"))
    base = one_line(state.get("baseBranch"))
    labelled = [("Branch", f"{branch} onto {base}" if branch else f"none yet, starts from {base}")] if base else []
    goal = whole(handoff.get("goal"))
    if goal != build_progress(state)["task"]:  # else the task says it
        labelled += [("Goal", text) for text in lines(goal)]
    questions = state.get("questions") or []
    if not state.get("presented"):  # else they are what the work waits for
        labelled += [("Question", text) for text in lines([item.get("text") for item in questions if item.get("status") == "open"])]
    labelled += [("Question", text) for text in lines(handoff.get("openQuestions"))]
    labelled += [("Answered", one_line(f"{item.get('text')} → {item.get('answer')}")) for item in questions if item.get("status") != "open"]
    labelled += [("Done", text) for text in lines(handoff.get("done"))]
    labelled += [("Next", text) for text in lines(handoff.get("next"))]
    labelled += [("User decided", text) for text in lines(handoff.get("decisions"))]
    labelled += [("Approved", one_line(item.get("gate")).removesuffix("-approved")) for item in state.get("approvals") or []]
    if state.get("proposalReport"):
        labelled.append(("Proposal", one_line(state.get("proposalReport"))))
    labelled += [("File", text) for text in lines(handoff.get("files"))]
    for entry in (state.get("notebook") or [])[-TAIL:]:
        labelled.append(("Notebook", one_line(f"{entry.get('kind')}: {entry.get('text')}")))
    for entry in reversed((state.get("history") or [])[-TAIL:]):
        # UTC, because the lines travel with the branch and must read the same on every machine.
        labelled.append(("Recent", one_line(f"{str(entry.get('at'))[11:16]} UTC {entry.get('detail')}")))
    items.extend({"label": label, "text": text} for label, text in labelled)
    return items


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
    for item in items:
        if not isinstance(item, dict):
            continue
        if item.get("kind") == "flow" and isinstance(item.get("label"), str):
            return item["label"]
        if item.get("label") == "Flow" and isinstance(item.get("text"), str):
            return item["text"]
    return None


def decision_texts(decisions: list) -> list[str]:
    """Decision lines, whether stored as strings or {text, at, agent} objects."""
    return [item["text"] if isinstance(item, dict) else item for item in decisions]


def check_spec_version(skill: Path) -> tuple[int, int, int]:
    """Verify the transparent-agent skill implements a compatible standard version (1.x >= 1.0.0)."""
    skill_md = skill / "SKILL.md"
    expected = ".".join(str(part) for part in MIN_SPEC_VERSION)
    if not skill_md.is_file():
        raise ProgressFileError(
            f"transparent-agent skill at '{skill}' has no SKILL.md (expected spec {MIN_SPEC_VERSION[0]}.x >= {expected}); update the skill."
        )
    match = SPEC_VERSION_PATTERN.search(skill_md.read_text(encoding="utf-8", errors="replace"))
    if not match:
        raise ProgressFileError(
            f"transparent-agent skill at '{skill}' does not declare spec-version (expected {MIN_SPEC_VERSION[0]}.x >= {expected}); update the skill."
        )
    found = tuple(int(part) for part in match.groups())
    if found[0] != MIN_SPEC_VERSION[0] or found < MIN_SPEC_VERSION:
        found_text = ".".join(str(part) for part in found)
        raise ProgressFileError(
            f"transparent-agent skill at '{skill}' implements spec {found_text}, but this workflow requires {MIN_SPEC_VERSION[0]}.x (>= {expected}); update the skill or workflow."
        )
    return found


def report_plan(reporter: Reporter, command: str, facts: list[str], new: dict) -> None:
    """Hand over the facts and the plan; a flow from before the plan was kept has none, and its file is left as it is."""
    plan = new.get("plan", [])
    left = [part for part in plan if part["state"] != "done"]
    # The standard's script takes a plan only with something left to do, so a
    # finished one is given with its last step open, which is then completed.
    open_steps = left or plan[-1:]
    if not plan:
        reporter.call(command, *facts)
        return
    done = plan[: len(plan) - len(open_steps)]
    arguments = [*facts, "--plan", *(part["name"] for part in open_steps), "--done", *(part["name"] for part in done)]
    if open_steps[0].get("status"):
        arguments += ["--status", open_steps[0]["status"]]
    if new.get("step"):
        arguments += ["--step", new["step"]]
    reporter.call(command, *arguments)
    if not left:
        reporter.call("update", "--next")


def update(root: Path, state: dict | None, skill: Path, agent: str | None = None) -> None:
    """Report a running flow; end the report when none runs."""
    check_spec_version(skill)
    reporter = Reporter(skill, root)
    if state is None or state.get("finishedAt"):
        try:
            if read_own(root / FILE) is not None:
                if state is not None:
                    report_plan(reporter, "update", [], build_progress(state))
                if state is not None and (root / EXTENSION_FILE).is_file():
                    extend(reporter, state)
                reporter.call("finish")
                if state is None:
                    reporter.call("clear")
        except ProgressFileError:
            pass
        return

    if not (root / EXTENSION_FILE).is_file():
        return  # the state is in an older place until its next change, so no report could be told to be this flow's
    old = read_own(root / FILE)
    new = build_progress(state)
    if old is not None and old.get("state") == "finished":
        old = None  # finished work is kept on disk; a new flow starts afresh
    if reported_flow(root) not in (None, state["flow"]):
        old = None  # another flow's report, so this one starts afresh
    facts = ["--task", new["task"]]
    if "doneWhen" in new:
        facts += ["--done-when", *lines(new["doneWhen"])]
    changed = old is not None and any(old.get(name) != new.get(name) for name in ("task", "doneWhen"))
    if old is not None and "plan" in new:
        changed = changed or any(old.get(name) != new.get(name) for name in ("plan", "step"))
    if old is None:
        # Every flow's instructions already lead to its progress, and its clean-tree
        # checks would trip over a changed AGENTS.md. Replacing is safe: the file
        # is this flow's own, or there is none.
        report_plan(reporter, "start", [*facts, "--no-section", "--replace"], new)
    elif new["state"] == "working" or changed:
        report_plan(reporter, "update", facts, new)
    if agent and (old or {}).get("agent") != agent:
        reporter.call("take-over", "--agent", agent)
    if decision_texts((old or {}).get("decisions", [])) != new.get("decisions", []):
        reporter.call("decide", "--replace", *new.get("decisions", []))
    extend(reporter, state)
    if new["state"] == "waiting":
        reporter.call("wait", *new["waitingFor"])


def extend(reporter: Reporter, state: dict) -> None:
    """Show the flow's own lines, in the state file."""
    path = reporter.root / EXTENSION_FILE
    items = extension_items(state)
    listed = EXTENSION in json.loads((reporter.root / FILE).read_text(encoding="utf-8")).get("extensions", [])
    if listed and json.loads(path.read_text(encoding="utf-8")).get("items") == items:
        return
    reporter.call("extend", EXTENSION, "--items-json", json.dumps(items, ensure_ascii=False))
