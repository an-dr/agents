"""The concrete steps of the work, kept in the workflow state.

The agent names its own steps; every build iteration is a step the controller
adds and completes itself. The first unfinished step is the current one.
"""

from __future__ import annotations


# The longest status the Transparent Agent standard takes.
MAX_STATUS_LENGTH = 32


class PlanError(ValueError):
    """A plan command that cannot be carried out."""


def one_line(value: object) -> str:
    # A leading hyphen would make the text an option of the command that takes it.
    return " ".join(str(value or "").split()).lstrip("- ")


def current(state: dict) -> dict | None:
    return next((step for step in state.get("plan") or [] if step.get("state") == "current"), None)


def own_steps_left(state: dict) -> list[dict]:
    """Unfinished steps the agent named, without the build iterations."""
    return [step for step in state.get("plan") or [] if step.get("state") != "done" and not step.get("incrementId")]


def sync(state: dict) -> None:
    """Bring the build iterations into the plan and make its first unfinished step current."""
    plan = state.get("plan") or []
    increments = state.get("increments") or []
    kept = {step["incrementId"]: step for step in plan if step.get("incrementId")}

    def iteration(increment: dict) -> dict:
        name = one_line(f"{increment.get('scope')}: {increment.get('description')}")
        return {**kept.get(increment["id"], {}), "name": name, "incrementId": increment["id"]}

    completed = {item["id"] for item in increments if item.get("status") == "completed"}
    done = [step for step in plan if step.get("state") == "done" and step.get("incrementId", None) in (None, *completed)]
    listed = {step.get("incrementId") for step in done}
    done += [iteration(item) for item in increments if item["id"] in completed - listed]
    own = own_steps_left(state)
    iterations = [iteration(item) for item in increments if item["id"] not in completed]
    # Steps named while an iteration is being built come after the iterations.
    left = [*iterations, *own] if state.get("currentIncrementId") else [*own, *iterations]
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
        raise PlanError("The plan has no unfinished step; name what is left with set-plan --items '<step>'.")
    if step.get("incrementId"):
        raise PlanError(f"'{step['name']}' is a build iteration; advance completes it when it leaves COMMIT.")
    step["state"] = "done"
    sync(state)
    return step["name"]


def describe_current(state: dict, status: str | None, text: str | None) -> None:
    """Say what happens in the current step; an empty text clears it."""
    step = current(state)
    if step is None:
        raise PlanError("The plan has no unfinished step; name what is left with set-plan --items '<step>'.")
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
