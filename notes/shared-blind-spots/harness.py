"""Run an adapter on a schedule of provider publishes and polls, and record what happened.

A schedule is a list of steps: a provider publish (`merge_parent`, `retarget`, ...) or `poll`.
The harness writes each run as a trace for `spock trace` and one for `everystate conform`.
It names each poll after the situation the facts put it in (`situation`), never after what
the adapter decided, so a trace's coverage says which in-between states the polls saw.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import oracle
from adapter import ADAPTERS, ON_PARENT, WAITING, Provider, Snapshot
from scheduler import Scheduler

HERE = Path(__file__).resolve().parent
POLL = "poll"

TLA_ACTIONS = {
    "merge_parent": "MergeParent",
    "retarget": "Retarget",
    "push_head": "PushHead",
    "advance_target": "AdvanceTarget",
    "approve": "Approve",
    "withdraw": "Withdraw",
    "poll_withdrawn": "PollWithdrawn",
    "poll_parent_open": "PollParentOpen",
    "poll_mid_rebase": "PollMidRebase",
    "poll_review_pending": "PollReviewPending",
    "poll_base_stale": "PollBaseStale",
    "poll_ready": "PollReady",
}


def situation(snap: Snapshot) -> str:
    """The poll's name: the situation that the provider's facts alone put it in."""
    if snap["withdrawn"]:
        return "poll_withdrawn"
    if snap["parent"] == "Open":
        return "poll_parent_open"
    if snap["base"] == "ParentBranch" or snap["head_on"] == ON_PARENT:
        return "poll_mid_rebase"
    if snap["review"] != snap["head"]:
        return "poll_review_pending"
    if snap["head_on"] != snap["target"]:
        return "poll_base_stale"
    return "poll_ready"


def run(schedule: list[str], variant: str) -> list[dict[str, object]]:
    """Run one adapter on a schedule. Returns trace lines in spock's format."""
    provider = Provider()
    adapter = ADAPTERS[variant]()
    lines: list[dict[str, object]] = [{"state": {**provider.snapshot(), **adapter.decisions()}}]
    for step in schedule:
        if step == POLL:
            if adapter.ticket != WAITING:
                continue  # the queue polls only the tickets that wait
            snap = provider.snapshot()
            name = situation(snap)
            adapter.poll(snap)
        else:
            provider.publish(step)
            name = step
        lines.append({"action": name, "state": {**provider.snapshot(), **adapter.decisions()}})
    return lines


def tla_lines(lines: list[dict[str, object]]) -> list[dict[str, object]]:
    """The same run with the TLA+ action names, for `everystate conform`."""
    return [
        {**line, "action": TLA_ACTIONS[str(line["action"])]} if "action" in line else line
        for line in lines
    ]


def write(path: Path, lines: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))


def sequences() -> dict[str, list[str]]:
    data = json.loads((HERE / "sequences.json").read_text())
    return {name: steps for name, steps in data.items() if not name.startswith("_")}


def atomic_schedule(seed: int) -> list[str]:
    """The old test generator. It publishes the parent's merge and the rebased child at once,
    with no poll between them, and the review always lands before anything else moves Main.
    """
    rng = random.Random(seed)
    steps = [POLL] * rng.randint(0, 2)
    steps += ["merge_parent", "retarget", "push_head"]
    steps += [POLL] * rng.randint(1, 2)
    if rng.random() < 0.2:
        return [*steps, "withdraw", POLL]
    steps += ["approve"] + [POLL] * rng.randint(1, 2)
    if rng.random() < 0.5:
        steps.append("advance_target")
    return steps


def scenarios() -> tuple[oracle.Sources, dict[str, dict]]:
    data = json.loads((HERE / "scenarios.json").read_text())
    base = {(f, e): v for f, entries in data["_base"].items() for e, v in entries.items()}
    return base, {name: s for name, s in data.items() if not name.startswith("_")}


def run_seats(name: str, variant: str, seats: int = 2) -> list[dict[str, object]]:
    """Run one scheduler on a scenario of scenarios.json. Returns trace lines for seats.spock.

    The `clash` and `same_file` facts come from the oracle, not from the scheduler.
    """
    base, all_scenarios = scenarios()
    scenario = all_scenarios[name]
    changes = {int(r): c for r, c in scenario["changes"].items()}
    queue: dict[str, set[int]] = {
        "running": {0},
        "waiting": set(changes) - {0},
        "reviewed": set(scenario["reviewed"]),
        "cancelled": set(),
        "expired": set(),
    }
    fixed_facts = oracle.facts(base, changes)
    scheduler = Scheduler(changes, seats, variant)

    def state() -> dict[str, object]:
        return {**{k: sorted(v) for k, v in queue.items()}, **fixed_facts}

    lines: list[dict[str, object]] = [{"state": state()}]
    for step in scenario["steps"]:
        if step == "tick":
            r = scheduler.tick(queue)
            if r is None:
                line: dict[str, object] = {"action": "idle"}
            else:
                queue["waiting"].discard(r)
                queue["running"].add(r)
                line = {"action": "admit", "args": [r]}
        else:
            event, r = step.split()
            if event == "finish":
                queue["running"].discard(int(r))
            elif event == "approve":
                queue["reviewed"].add(int(r))
            else:
                queue[{"cancel": "cancelled", "expire": "expired"}[event]].add(int(r))
            line = {"action": event, "args": [int(r)]}
        lines.append({**line, "state": state()})
    return lines
