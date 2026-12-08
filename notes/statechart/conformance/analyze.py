"""Check each test's runs of statechart.py against the lifecycle model, and map them onto it.

Usage: python3 analyze.py TRACES [--out results.json]

TRACES has a folder per test, as tracer/lifecycle_trace_plugin.py writes them, with a
run-PID.jsonl per run of the command. Each run goes through `spock trace --json` against
notes/statechart/spock/traced.spock. A run that matches gives one behavior of the model.

spock fills the steps that no process logs (hidden steps) with any choice that fits, so
the behavior it reports is one explanation of the run, not a record of it. Only logged
steps count as covered, and only in fields that the logged steps fix:
  - chart arrows: (cmd, action, cmd), the view of chart/model.chart.json (57 arrows, from
    the P6 probes). A hidden step can't move `cmd` except to Killed, so a logged step's
    phases are fixed.
  - fine arrows: (cmd and known, action, cmd and known). `known` (the janitor has the
    worker's pid) is set only by tell_janitor, which is logged, so it is fixed too. It
    separates a janitor that can kill the check from one that can't.
Hidden steps are listed apart, as inferred, and never count toward a cover.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = HERE.parent / "spock" / "traced.spock"
CHART = HERE / "chart" / "model.chart.json"
OUTSIDE = {"check_ends", "check_killed", "press_ctrl_c", "janitor_dies", "command_killed"}

Arrow = tuple[str, str, str]


def short(action: str) -> str:
    return action.split("::")[-1]


def trace(run: Path) -> dict:
    r = subprocess.run(
        ["spock", "trace", str(SPEC), str(run), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"outcome": {"kind": "error", "message": r.stderr.strip()}}


def steps(report: dict) -> list[tuple[dict, dict]]:
    behavior = report.get("behavior") or []
    return list(zip(behavior, behavior[1:]))


def chart(s: dict) -> str:
    return s["cmd"]


def fine(s: dict) -> str:
    return f"{s['cmd']}{'+pid' if s['known'] else ''}"


def arrows(report: dict, view) -> tuple[set[Arrow], set[Arrow]]:
    logged: set[Arrow] = set()
    inferred: set[Arrow] = set()
    for before, after in steps(report):
        arrow = (view(before["state"]), short(after["action"]), view(after["state"]))
        (logged if after["line"] is not None else inferred).add(arrow)
    return logged, inferred - logged


def cover(sets: dict[str, set[Arrow]]) -> list[str]:
    """A greedy covering set: tests in order of how many arrows they add."""
    left = set().union(*sets.values())
    chosen: list[str] = []
    while left:
        best = max(sets, key=lambda n: len(left & sets[n]))
        chosen.append(best)
        left -= sets[best]
    return chosen


def subsumed(sets: dict[str, set[Arrow]]) -> dict[str, list[str]]:
    """Each test whose arrows another test also drives, with the tests that do."""
    out = {}
    for n, s in sets.items():
        others = [m for m, t in sets.items() if m != n and s <= t and (s < t or m < n)]
        if others:
            out[n] = others
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()

    model = {(f, short(act), t) for f, act, t in json.loads(CHART.read_text())["edges"]}
    command = {x for x in model if x[1] not in OUTSIDE}
    logged: dict[str, set[Arrow]] = {}
    inferred: dict[str, set[Arrow]] = {}
    logged_fine: dict[str, set[Arrow]] = {}
    outcomes: dict[str, list[str]] = {}
    for folder in sorted(p for p in a.traces.iterdir() if p.is_dir()):
        runs = sorted(folder.glob("run-*.jsonl"))
        if not runs:
            continue
        name = folder.name
        logged[name], inferred[name], logged_fine[name], outcomes[name] = set(), set(), set(), []
        for run in runs:
            report = trace(run)
            outcomes[name].append(report["outcome"]["kind"])
            o, i = arrows(report, chart)
            logged[name] |= o
            inferred[name] |= i
            logged_fine[name] |= arrows(report, fine)[0]
        inferred[name] -= logged[name]

    all_logged = set().union(*logged.values())
    all_inferred = set().union(*inferred.values()) - all_logged
    groups: dict[frozenset, list[str]] = defaultdict(list)
    for name, s in logged_fine.items():
        groups[frozenset(s)].append(name)
    results = {
        "model_arrows": len(model),
        "command_arrows": len(command),
        "tests_with_runs": len(logged),
        "runs": sum(len(v) for v in outcomes.values()),
        "not_matching": {n: o for n, o in outcomes.items() if set(o) != {"matches"}},
        "outside_model": sorted((all_logged | all_inferred) - model),
        "logged_arrows": sorted(all_logged),
        "inferred_only_arrows": sorted(all_inferred),
        "untested_command_arrows": sorted(command - all_logged),
        "untested_outside_arrows": sorted((model - command) - all_logged),
        "groups": sorted(
            ({"tests": v, "arrows": sorted(k)} for k, v in groups.items()),
            key=lambda g: -len(g["tests"]),
        ),
        "cover_chart": cover(logged),
        "cover_fine": cover(logged_fine),
        "subsumed_fine": subsumed(logged_fine),
    }
    if a.out:
        a.out.write_text(json.dumps(results, indent=2) + "\n")

    print(
        f"{results['tests_with_runs']} tests ran the command into the lifecycle; {results['runs']} runs."
    )
    print(f"Runs that don't match the model: {results['not_matching'] or 'none'}")
    print(
        f"Chart arrows: {len(model)} in the model ({len(command)} the command's own steps); "
        f"{len(all_logged)} logged, {len(all_inferred)} more only inferred."
    )
    print(f"Arrows outside the model: {results['outside_model'] or 'none'}\n")
    print("Groups of tests with the same logged fine arrows:")
    for g in results["groups"]:
        more = " ..." if len(g["tests"]) > 2 else ""
        print(
            f"- {len(g['tests'])} test(s), {len(g['arrows'])} arrows: {', '.join(g['tests'][:2])}{more}"
        )
    print(
        f"\nGreedy cover of the logged chart arrows: {len(results['cover_chart'])} tests; "
        f"of the logged fine arrows: {len(results['cover_fine'])} tests."
    )
    for n in results["cover_fine"]:
        print(f"- {n}")
    big = set(results["groups"][0]["tests"])
    print(
        f"\nTests whose logged fine arrows another test also drives, besides the {len(big)} "
        "that share the plain successful run:"
    )
    for n, o in results["subsumed_fine"].items():
        if n not in big:
            print(f"- {n}: within {', '.join(o[:2])}{' ...' if len(o) > 2 else ''}")
    print("\nThe command's own arrows that no test drives:")
    for x in results["untested_command_arrows"]:
        print(f"- {x[0]} --{x[1]}--> {x[2]}")
    print(f"\nOutside events that no logged step shows: {len(results['untested_outside_arrows'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
