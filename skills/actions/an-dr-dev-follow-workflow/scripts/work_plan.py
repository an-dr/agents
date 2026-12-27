"""The concrete steps of the work, kept in the workflow state.

The agent names its own steps. The controller adds and completes the rest: the
mandatory steps of the flow, a `[TBD: ...]` placeholder where work is not decided
yet, and every build iteration. The first unfinished step is the current one, and
the handover stays unfinished until the flow finishes, so the plan never looks
done before the flow is.
"""

from __future__ import annotations


# The longest status the Transparent Agent standard takes.
MAX_STATUS_LENGTH = 32

PLANNING = ("INTAKE", "DESIGN", "SPLIT")
# The mandatory steps before the result approval: key, name, and the phases in
# which the step is not done yet.
GATED_STAGES = (
    ("request", "Agree on the request", PLANNING[:1]),
    ("design", "Design the solution and get it approved", PLANNING[:2]),
    ("split", "Split the work into build iterations", PLANNING),
)
APPROVAL = "Request the final approval"
HANDOVER = "Clean up and hand over the work"
STAGES = {
    "Vibe": (("verify", "Verify and commit the result", ("BUILD", "VERIFY", "COMMIT")),),
    "Spec": GATED_STAGES,
    "Supervised": GATED_STAGES,
}


class PlanError(ValueError):
    """A plan command that cannot be carried out."""


def one_line(value: object) -> str:
    # A leading hyphen would make the text an option of the command that takes it.
    return " ".join(str(value or "").split()).lstrip("- ")


def current(state: dict) -> dict | None:
    return next((step for step in state.get("plan") or [] if step.get("state") == "current"), None)


def own_steps_left(state: dict) -> list[dict]:
    """Unfinished steps the agent named, without the controller's own."""
    return [
        step for step in state.get("plan") or []
        if step.get("state") != "done" and not step.get("incrementId") and not step.get("stage")
    ]


def open_stages(state: dict) -> dict[str, str]:
    """The flow's mandatory steps and placeholders that are not done, by key, in order."""
    if state.get("finishedAt"):
        return {}
    phase = state.get("phase")
    stages = {key: name for key, name, phases in STAGES[state["flow"]] if phase in phases}
    if state["flow"] != "Vibe" and phase in PLANNING and not state.get("increments"):
        stages["iterations"] = "[TBD: The build iterations that deliver the approved design.]"
    if not any(item.get("gate") == "result-approved" for item in state.get("approvals") or []):
        stages["approval"] = APPROVAL
        stages["changes"] = "[TBD: The changes you ask for after seeing the result.]"
    stages["handover"] = HANDOVER
    return stages


def closed_stages(state: dict, still_open: dict[str, str]) -> dict[str, str]:
    """The mandatory steps that are done; a placeholder is replaced, never done."""
    every = {key: name for key, name, _ in STAGES[state["flow"]]}
    every |= {"approval": APPROVAL, "handover": HANDOVER}
    return {key: name for key, name in every.items() if key not in still_open}


def sync(state: dict) -> None:
    """Bring the mandatory steps and the build iterations into the plan and make its first unfinished step current."""
    plan = state.get("plan") or []
    increments = state.get("increments") or []
    kept = {step["incrementId"]: step for step in plan if step.get("incrementId")}
    kept_stages = {step["stage"]: step for step in plan if step.get("stage")}

    def iteration(increment: dict) -> dict:
        name = one_line(f"{increment.get('scope')}: {increment.get('description')}")
        return {**kept.get(increment["id"], {}), "name": name, "incrementId": increment["id"]}

    def stage(key: str, name: str) -> dict:
        return {**kept_stages.get(key, {}), "name": name, "stage": key}

    completed = {item["id"] for item in increments if item.get("status") == "completed"}
    still_open = open_stages(state)
    closed = closed_stages(state, still_open)
    done = [
        step for step in plan
        if step.get("state") == "done" and step.get("incrementId") in (None, *completed) and step.get("stage") in (None, *closed)
    ]
    listed = {step.get("incrementId") for step in done}
    done += [iteration(item) for item in increments if item["id"] in completed - listed]
    listed = {step.get("stage") for step in done}
    for key, name in closed.items():
        if key in listed:
            continue
        # Planning comes before the iterations, also in a plan that got its mandatory steps later.
        first = next((at for at, step in enumerate(done) if step.get("incrementId")), len(done))
        done.insert(first if key in ("request", "design", "split") else len(done), stage(key, name))

    own = own_steps_left(state)
    iterations = [iteration(item) for item in increments if item["id"] not in completed]
    stages = [stage(key, name) for key, name in still_open.items()]
    ending = [step for step in stages if step["stage"] in ("approval", "changes", "handover")]
    before = [step for step in stages if step not in ending]
    # Steps named while an iteration is being built come after the iterations.
    left = [*iterations, *own] if state.get("currentIncrementId") else [*own, *before, *iterations]
    left += ending
    for position, step in enumerate([*done, *left]):
        step["state"] = "done" if position < len(done) else "current" if position == len(done) else "next"
        if step["state"] != "current":
            step.pop("status", None)
            step.pop("text", None)
    state["plan"] = [*done, *left]


def replace(state: dict, names: list[str] | None) -> None:
    """Replace the agent's unfinished steps; finished steps and build iterations stay.
    No names drop them, which only build iterations that are left make possible."""
    steps = [name for name in map(one_line, names or []) if name]
    iterations_left = any(item.get("status") != "completed" for item in state.get("increments") or [])
    if not steps and not iterations_left:
        raise PlanError("Name at least one concrete step, such as 'Analyse the repository'.")
    unfinished = own_steps_left(state)
    old = {step["name"]: step for step in unfinished}
    state["plan"] = [step for step in state.get("plan") or [] if step not in unfinished]
    state["plan"] += [{**old.get(name, {}), "name": name, "state": "next"} for name in steps]
    sync(state)


def finish_current(state: dict) -> str:
    """Complete the current step and return its name."""
    step = current(state)
    if step is None:
        raise PlanError("The flow is finished, so its plan has no unfinished step.")
    if step.get("incrementId"):
        raise PlanError(f"'{step['name']}' is a build iteration; advance completes it when it leaves COMMIT.")
    if step.get("stage"):
        raise PlanError(f"'{step['name']}' is a mandatory step of the flow; the flow completes it: advance, approve, or finish.")
    step["state"] = "done"
    sync(state)
    return step["name"]


def describe_current(state: dict, status: str | None, text: str | None) -> None:
    """Say what happens in the current step; an empty text clears it."""
    step = current(state)
    if step is None:
        raise PlanError("The flow is finished, so its plan has no unfinished step.")
    if status is None and text is None:
        raise PlanError("set-step needs --status, --text, or both.")
    if status is not None and len(one_line(status)) > MAX_STATUS_LENGTH:
        raise PlanError(f"--status is 1-3 words, at most {MAX_STATUS_LENGTH} characters; put the rest in --text.")
    for field, value in (("status", status), ("text", text)):
        if value is None:
            continue
        if one_line(value):
            step[field] = one_line(value)
        else:
            step.pop(field, None)


def problem(state: dict) -> str | None:
    """What makes the stored plan malformed, or None."""
    for step in state.get("plan") or []:
        if not isinstance(step, dict) or not one_line(step.get("name")) or step.get("state") not in ("done", "current", "next"):
            return "Workflow contains a malformed plan step."
    return None
