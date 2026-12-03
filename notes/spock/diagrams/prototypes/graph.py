"""Validate a `spock check --dump-graph` file and project it through a canonical view.

usage: python3 graph.py validate DUMP DISTINCT
       python3 graph.py chart BENCH DUMP OUT.json [--with-outside]
"""

from __future__ import annotations

import json
import sys
import time


def as_map(pairs):
    return {k if isinstance(k, str) else json.dumps(k): v for k, v in pairs}


def ctor(v):
    """The constructor name of a spock JSON value: `"Idle"` or `{"Busy": 0}` -> Busy."""
    return v if isinstance(v, str) else next(iter(v))


def b1(s):
    return ctor(as_map(s["status"])["w1"])


def b2(s):
    return as_map(s["rm_state"])["r1"]


def b3(s):
    tm = s["tm_state"]
    tm = tm if isinstance(tm, str) else ("Committed" if tm["Done"]["committed"] else "Aborted")
    return f"TM:{tm}/r1:{as_map(s['rm_state'])['r1']}"


def b4(s):
    return as_map(s["writer_pc"])["w"]


def b5(s):
    return str(len(s["phase1a"]))


VIEWS = {"B1": b1, "B2": b2, "B3": b3, "B4": b4, "B5": b5}


CHECKS = {}


def read(path):
    states, steps, end = {}, [], None
    with open(path) as f:
        for line in f:
            d = json.loads(line)
            if "id" in d:
                states[d["id"]] = d
            elif "from" in d:
                steps.append(d)
            elif "checks" in d:
                CHECKS[path] = d["checks"]
            else:
                end = d["end"]
    return states, steps, end


def validate(path, distinct):
    states, steps, end = read(path)
    problems = []
    if end is None:
        problems.append("no end line")
    ids = sorted(states)
    if ids != list(range(len(ids))):
        problems.append("ids are not 0..n-1")
    explored = [i for i in ids if not states[i].get("outside")]
    outside = [i for i in ids if states[i].get("outside")]
    if explored != list(range(len(explored))):
        problems.append("explored states are not numbered first")
    if len(explored) != distinct:
        problems.append(f"explored {len(explored)} != spock check distinct {distinct}")
    if end and (end["distinct"] != distinct or end["states"] != len(ids) or end["steps"] != len(steps)):
        problems.append(f"end line disagrees: {end}")
    incoming = set()
    for st in steps:
        if st["from"] not in states or st["to"] not in states:
            problems.append(f"dangling step {st}")
            continue
        if states[st["from"]].get("outside"):
            problems.append(f"step out of an unexplored state {st}")
        incoming.add(st["to"])
    unreached = [i for i in ids if not states[i]["initial"] and i not in incoming]
    if unreached:
        problems.append(f"{len(unreached)} non-initial states with no step into them")
    dup = len(steps) - len({(s["from"], s["to"], s["action"], json.dumps(s["args"])) for s in steps})
    initial = sum(1 for i in ids if states[i]["initial"])
    stutters = sum(1 for s in steps if s["from"] == s["to"])
    summary = {
        "states": len(ids),
        "explored": len(explored),
        "outside": len(outside),
        "initial": initial,
        "steps": len(steps),
        "self_loops": stutters,
        "duplicate_steps": dup,
        "states_breaking": sum(1 for i in ids if states[i]["breaks"]),
        "steps_breaking": sum(1 for s in steps if s["breaks"]),
        "generated": end and end["generated"],
        "problems": problems,
    }
    print(json.dumps(summary))
    return not problems


def chart(bench, path, out, with_outside=False, rules=None, runs=1, seconds=None, notes=""):
    """Two passes over the dump, keeping one label per state: the states, then the steps."""
    t0 = time.perf_counter()
    view = VIEWS[bench]
    label, initial, checks = {}, set(), {"invariants": [], "step_properties": []}
    count, broke = {}, {}
    names = list(rules or [])
    with open(path) as f:
        for line in f:
            if line.startswith('{"from"'):
                continue
            d = json.loads(line)
            if "checks" in d:
                checks = d["checks"]
                names = names or list(checks["invariants"])
                continue
            if "id" not in d or (d.get("outside") and not with_outside):
                continue
            lab = label[d["id"]] = view(d["state"])
            if d["initial"]:
                initial.add(lab)
            count[lab] = count.get(lab, 0) + 1
            for r in d["breaks"]:
                if r not in names:
                    names.append(r)
                broke.setdefault(r, {})[lab] = broke.get(r, {}).get(lab, 0) + 1
    edges, broken_steps = set(), set()
    with open(path) as f:
        for line in f:
            if not line.startswith('{"from"'):
                continue
            d = json.loads(line)
            broken_steps.update(d["breaks"])
            if d["from"] != d["to"] and d["from"] in label and d["to"] in label:
                edges.add((label[d["from"]], d["action"], label[d["to"]]))
    marks = {
        r: {
            "breaks": sorted(k for k, n in broke.get(r, {}).items() if n == count[k]),
            "mayBreak": sorted(k for k, n in broke.get(r, {}).items() if n < count[k]),
        }
        for r in names
    }
    if checks["step_properties"]:
        notes += (f" Step properties checked on every step: {checks['step_properties']}; "
                  f"broken by some step: {sorted(broken_steps)}.")
    project = time.perf_counter() - t0
    doc = {
        "bench": bench,
        "approach": "P3",
        "states": sorted(set(label.values())),
        "initial": sorted(initial),
        "edges": [list(e) for e in sorted(edges)],
        "marks": marks,
        "runs": runs,
        "seconds": round((seconds or 0) + project, 3),
        "notes": notes.strip(),
    }
    with open(out, "w") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print(f"{bench}: {len(doc['states'])} chart states, {len(edges)} edges, projection {project:.2f} s")
    return doc


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "validate":
        sys.exit(0 if validate(sys.argv[2], int(sys.argv[3])) else 1)
    raise SystemExit("use as a module for chart")
