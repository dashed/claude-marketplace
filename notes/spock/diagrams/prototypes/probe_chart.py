#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Draw a checked chart of a spock model from spock probes (proposal P6).

The chart's states are the values of a view, a spock expression over `self`. Each candidate
chart state, arrow and rule mark is a probe: a spock invariant or step property that breaks
exactly when the candidate happens. The script copies the spec into a work directory,
appends the probes and a model that inherits the user's model (`..MODEL;`), and runs
`spock check --json`. spock stops at the first violation, so each run confirms one
candidate, with its shortest behavior as the witness, and the probe is removed for the next
run. The last run of each phase finds nothing and explores the whole model: every candidate
left is absent.

Phases (each runs until a run finds nothing):
  1. states: `!(view == v)` per words key v, and `view in keys` for completeness.
     A violation at the initial state means v is initial.
  2. rules: the model's invariants as they are. A rule that holds everywhere marks nothing.
     Each broken rule gives its shortest bug path.
  3. pairs and marks: per reachable from and to, `!(view(s) == from && view(next) == to)`;
     per broken rule r and reachable v, `!(view == v && !r)` (a state breaks r) and
     `!(view == v && r)` (a state keeps r).
  4. arrows: per pair found and step-naming action a,
     `!(view(s) == from && view(next) == to && own_a(s, next))`, with the action's
     parameters bound by `exists p: T`. own_a excludes the steps of the actions a reaches by
     tail calls on self, because spock names those steps after the inner action.
  spock skips steps that don't change the state, so self-loops are steps that change it.
  An action's arguments are bound as next binds them (`any i in S { self.a(i) }` gives
  `exists i in S { steps_to(s.a(i), next) }`), or by type with --args type.

Cover mode (--cover --view-py twin.py): with a Python copy of the view, every run carries
one probe per kind of fact, each true of the facts the chart already has: the states, one
per step-naming action, and, per rule, the states where it breaks (and, once it breaks,
where it keeps). A violation is a fact the chart lacks; the twin reads its chart values from
the trace's last step. Runs = facts - those learned from the same last step + 1, and only
the last run explores the whole model. A fact reported twice means the twin and the spock
view disagree, and the script stops.

Standard library only. Run with `uv run --no-config --script probe_chart.py ...` or python3.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

# ----------------------------------------------------------------------------------------
# A small reader of the parts of a .spock file the probes need.


def strip_comments(text: str) -> str:
    """Blank out `//` comments, keeping offsets."""
    return re.sub(r"//[^\n]*", lambda m: " " * len(m.group(0)), text)


def match_brace(text: str, open_at: int) -> int:
    """The index of the brace that closes the one at `open_at`."""
    depth = 0
    for i in range(open_at, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
    raise ValueError(f"unbalanced brace at {open_at}")


def split_top(text: str, sep: str) -> list[str]:
    """Split at `sep` outside brackets."""
    parts, depth, cur = [], 0, []
    for c in text:
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if c == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
    if "".join(cur).strip():
        parts.append("".join(cur))
    return [p.strip() for p in parts if p.strip()]


def enclosing_binders(body: str, pos: int) -> list[str]:
    """The binders of the `any x in s { .. }` blocks around `pos`, outermost first."""
    stack = []
    for i, ch in enumerate(body[:pos]):
        if ch == "{":
            stack.append(i)
        elif ch == "}" and stack:
            stack.pop()
    binders = []
    for i in stack:
        before = body[:i]
        start = max(before.rfind("{"), before.rfind("}"), before.rfind(";")) + 1
        m = re.search(r".*\bany\b(.*)$", before[start:], re.S)
        if m and m.group(1).strip():
            binders += split_top(m.group(1).strip(), ",")
    return binders


def call_args(body: str, open_paren: int) -> list[str]:
    depth = 0
    for i in range(open_paren, len(body)):
        if body[i] == "(":
            depth += 1
        elif body[i] == ")":
            depth -= 1
            if depth == 0:
                return split_top(body[open_paren + 1 : i], ",")
    raise ValueError("unbalanced parenthesis")


@dataclass
class Action:
    name: str
    owner: str  # the impl type, e.g. State
    params: list[tuple[str, str]]  # (name, type)
    has_self: bool
    body: str
    tail_calls: list[str] = field(default_factory=list)  # in the order they appear
    all_calls: set[str] = field(default_factory=set)
    own_step: bool = False
    # Each tail call: (callee, the binders of the `any` blocks around it, its arguments).
    sites: list[tuple[str, list[str], list[str]]] = field(default_factory=list)


@dataclass
class Model:
    name: str
    base: str | None
    settings: dict[str, str]  # key -> raw value, this model only
    atoms: dict[str, str]  # atom -> type, this model only


def read_spec(text: str) -> tuple[dict[str, Action], dict[str, Model]]:
    src = strip_comments(text)
    actions: dict[str, Action] = {}
    impls = []
    for m in re.finditer(r"\bimpl\s+(\w+)\s*\{", src):
        close = match_brace(src, m.end() - 1)
        impls.append((m.end(), close, m.group(1)))
    for m in re.finditer(r"\baction\s+(\w+)\s*\(([^)]*)\)\s*->\s*([\w:<>, ]+?)\s*\{", src):
        name, params_raw = m.group(1), m.group(2)
        close = match_brace(src, m.end() - 1)
        body = src[m.end() : close]
        owner = next((t for (a, b, t) in impls if a <= m.start() < b), "")
        params, has_self = [], False
        for p in split_top(params_raw, ","):
            if p == "self":
                has_self = True
            else:
                pn, pt = p.split(":", 1)
                params.append((pn.strip(), pt.strip()))
        actions[name] = Action(name, owner, params, has_self, body)
    names = set(actions)
    for a in actions.values():
        for c in re.finditer(r"\bself\.(\w+)\s*\(", a.body):
            callee = c.group(1)
            if callee not in names:
                continue
            a.all_calls.add(callee)
            # Inside steps_to(..) or enabled(..) it is no step.
            before = a.body[: c.start()]
            if re.search(r"\b(steps_to|enabled)\s*\(\s*$", before):
                continue
            # The statement it is in: since the last `;`, `{` or `}` at its depth.
            stmt_start = max(before.rfind(";"), before.rfind("{"), before.rfind("}"))
            stmt = before[stmt_start + 1 :]
            if re.search(r"\blet\b", stmt):
                continue  # `let s = self.x(..);` is not a tail call
            if callee not in a.tail_calls:
                a.tail_calls.append(callee)
            a.sites.append((callee, enclosing_binders(a.body, c.start()), call_args(a.body, c.end() - 1)))
        a.own_step = bool(re.search(r"\b(Self|" + re.escape(a.owner or "State") + r")\s*\{", a.body))
    models: dict[str, Model] = {}
    for m in re.finditer(r"\bmodel\s+(\w+)\s*\{", src):
        close = match_brace(src, m.end() - 1)
        body = src[m.end() : close]
        base, settings, atoms = None, {}, {}
        for item in split_top(body, ";"):
            if item.startswith(".."):
                base = item[2:].strip()
                continue
            tm = re.match(r"type\s+(\w+)\s*=\s*\{(.*)\}\s*$", item, re.S)
            if tm:
                for atom in split_top(tm.group(2), ","):
                    atoms[atom] = tm.group(1)
                settings["type " + tm.group(1)] = item
                continue
            km = re.match(r"(const\s+\w+|\w+)\s*=\s*(.*)$", item, re.S)
            if km:
                settings[km.group(1)] = km.group(2).strip()
        models[m.group(1)] = Model(m.group(1), base, settings, atoms)
    return actions, models


def resolved(models: dict[str, Model], name: str) -> tuple[dict[str, str], dict[str, str]]:
    """The settings and atoms of a model, through its `..base` chain."""
    chain, cur = [], name
    while cur:
        if cur not in models:
            raise SystemExit(f"no model {cur}")
        chain.append(models[cur])
        cur = models[cur].base
    settings, atoms = {}, {}
    for m in reversed(chain):
        settings.update(m.settings)
        atoms.update(m.atoms)
    return settings, atoms


def list_value(raw: str | None) -> list[str]:
    if not raw:
        return []
    raw = raw.strip()
    assert raw.startswith("[") and raw.endswith("]"), raw
    return split_top(raw[1:-1], ",")


# ----------------------------------------------------------------------------------------
# Probes.


@dataclass
class Probe:
    name: str  # spock fn name
    kind: str  # "inv" or "step"
    code: str  # the fn definition
    key: tuple  # what it stands for
    found: dict | None = None  # the run's report when it broke


@dataclass
class Runner:
    spock: str
    spec: Path
    model: str
    workdir: Path
    header: str  # spec text plus view and constants
    model_extra: list[str]  # lines added to the probe model
    batch: int
    cache_dir: Path
    log: list = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)
    counter: int = 0

    def run(self, phase: str, probes: list[Probe], shard: int = 0) -> dict:
        invs = [p.name for p in probes if p.kind == "inv"]
        steps = [p.name for p in probes if p.kind == "step"]
        text = self.header + "\n" + "\n".join(p.code for p in probes) + "\n"
        text += "model probe__run {\n    .." + self.model + ";\n"
        for line in self.model_extra:
            text += "    " + line + "\n"
        text += f"    invariants = [{', '.join(invs)}];\n"
        text += f"    step_properties = [{', '.join(steps)}];\n}}\n"
        path = self.workdir / f"{self.spec.stem}__probe{shard}.spock"
        # The probe file sits beside the copies of the files the spec uses.
        path.write_text(text)
        env = dict(os.environ, SPOCK_CACHE_DIR=str(self.cache_dir))
        t0 = time.perf_counter()
        proc = subprocess.run(
            [self.spock, "check", str(path), "--model", "probe__run", "--json", "--no-cache"],
            capture_output=True,
            text=True,
            env=env,
        )
        wall = time.perf_counter() - t0
        try:
            report = json.loads(proc.stdout)
        except json.JSONDecodeError:
            raise SystemExit(f"spock failed (exit {proc.returncode}):\n{proc.stderr}\n{proc.stdout}")
        out = report["outcome"]
        if out["kind"] == "error":
            raise SystemExit(f"spock error: {out.get('message')} at {out.get('location')}\n{path}")
        with self.lock:
            self.counter += 1
            self.log.append(
                {
                    "run": self.counter,
                    "phase": phase,
                    "shard": shard,
                    "probes": len(probes),
                    "outcome": out.get("name", out["kind"]),
                    "distinct": report["distinct"],
                    "generated": report["generated"],
                    "depth": report["depth"],
                    "spock_seconds": round(report["seconds"], 4),
                    "wall": round(wall, 4),
                }
            )
        return report

    def discover(self, phase: str, probes: list[Probe], jobs: int = 1) -> None:
        """Run until every probe is found or a run finds none."""
        if not probes:
            return
        shards = [probes[i::jobs] for i in range(jobs)] if jobs > 1 else [probes]

        def loop(shard_no: int, todo: list[Probe]) -> None:
            todo = list(todo)
            while todo:
                chunk = todo[: self.batch] if self.batch else todo
                report = self.run(phase, chunk, shard_no)
                out = report["outcome"]
                if out["kind"] == "ok":
                    todo = todo[len(chunk) :]
                    continue
                name = out.get("name")
                hit = next((p for p in chunk if p.name == name), None)
                if hit is None:
                    raise SystemExit(
                        f"the model broke something that is not a probe: {out}\n"
                        "(a field's range, an assumption or a deadlock): the probes can't go past it"
                    )
                hit.found = report
                todo.remove(hit)

        if len(shards) == 1:
            loop(0, shards[0])
        else:
            with concurrent.futures.ThreadPoolExecutor(len(shards)) as ex:
                list(ex.map(lambda a: loop(*a), enumerate(shards)))


def witness(report: dict) -> dict:
    tr = report["trace"]
    return {
        "length": len(tr),
        "steps": [[t["action"], t["args"]] for t in tr[1:]],
        "last_state": tr[-1]["state"] if tr else None,
    }


# ----------------------------------------------------------------------------------------
# Cover mode: with a Python twin of the view, one probe per kind of fact, each saying "this
# step (or state) is one the chart already has". A violation is a fact the chart lacks; the
# twin reads its chart values from the trace, and every step of the trace is harvested too.


def load_twin(path: Path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("probe_view_twin", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.value


def run_cover(args, runner, words, namers, own_expr, rules, actions, state_ty, V, notes, t_start) -> None:
    twin = load_twin(args.view_py)
    known: dict[str, dict] = {}  # chart value -> first trace that reached it
    initial: set[str] = set()
    edges: dict[tuple, dict] = {}  # (from, action, to) -> witness
    brk = {r: {} for r in rules}
    keep = {r: {} for r in rules}
    harvested = {"facts_beyond_the_reported_one": 0}
    names = {a: f"{actions[a].owner}::{a}" for a in namers}

    def val(state: dict) -> str:
        v = twin(state)
        if v not in words:
            raise SystemExit(f"the Python view gives {v!r}, which --words lacks: {json.dumps(state)}")
        return v

    def harvest(report: dict) -> int:
        tr = report["trace"]
        vals = [val(x["state"]) for x in tr]
        new = 0
        if tr and (len(tr) == 1 or not args.no_harvest):
            initial.add(vals[0])  # a trace starts in an initial state
        for i, v in enumerate(vals):
            if args.no_harvest and i < len(vals) - 1:
                continue
            if v not in known:
                known[v] = witness({"trace": tr[: i + 1]})
                new += 1
        if not args.no_harvest:
            for i in range(1, len(tr)):
                act = tr[i]["action"]
                if act and tr[i]["state"] != tr[i - 1]["state"]:
                    e = (vals[i - 1], act, vals[i])
                    if e not in edges:
                        edges[e] = witness({"trace": tr[: i + 1]})
                        new += 1
        return new

    def ors(terms: list[str]) -> str:
        return " || ".join(terms) if terms else "false"

    while True:
        probes = [Probe("probe__cs", "inv",
                        f"fn probe__cs(s: {state_ty}) -> Bool {{ {ors([f's.{V} == {k}' for k in known])} }}",
                        ("states",))]
        for i, a in enumerate(namers):
            have = [f"(s.{V} == {f} && next.{V} == {t})" for (f, act, t) in edges if act == names[a]]
            probes.append(Probe(f"probe__ca{i}", "step",
                                f"fn probe__ca{i}(s: {state_ty}, next: {state_ty}) -> Bool {{\n"
                                f"    {ors(have)} || !{own_expr[a]}\n}}", ("arrow", a)))
        for i, r in enumerate(rules):
            probes.append(Probe(f"probe__cb{i}", "inv",
                                f"fn probe__cb{i}(s: {state_ty}) -> Bool {{ {r}(s) || {ors([f's.{V} == {v}' for v in brk[r]])} }}",
                                ("breaks", r)))
            if brk[r]:  # a rule that never breaks marks nothing: its keeps don't matter
                probes.append(Probe(f"probe__ck{i}", "inv",
                                    f"fn probe__ck{i}(s: {state_ty}) -> Bool {{ !{r}(s) || {ors([f's.{V} == {v}' for v in keep[r]])} }}",
                                    ("keeps", r)))
        report = runner.run("cover", probes)
        out = report["outcome"]
        if out["kind"] == "ok":
            break
        hit = next((p for p in probes if p.name == out.get("name")), None)
        if hit is None:
            raise SystemExit(f"the model broke something that is not a probe: {out}")
        tr = report["trace"]
        new = harvest(report)
        last = val(tr[-1]["state"])
        if hit.key[0] == "arrow":
            e = (val(tr[-2]["state"]), names[hit.key[1]], last)
            if e not in edges:
                edges[e] = witness(report)
                new += 1
        elif hit.key[0] in ("breaks", "keeps"):
            marks = brk if hit.key[0] == "breaks" else keep
            if last not in marks[hit.key[1]]:
                marks[hit.key[1]][last] = witness(report)
                new += 1
        harvested["facts_beyond_the_reported_one"] += max(new - 1, 0)
        if not new:
            raise SystemExit(f"{hit.name} broke on a fact the chart has: the Python view and the spock view "
                             f"disagree on {json.dumps(tr[-2:])}")
    w = lambda v: words[v]  # noqa: E731
    marks_out, witnesses = {}, {}
    for (f, act, t), wi in edges.items():
        witnesses[f"{w(f)} | {act} | {w(t)}"] = wi
    for r in rules:
        b, k = set(brk[r]), set(keep[r])
        marks_out[r] = {"breaks": sorted({w(v) for v in b - k}), "mayBreak": sorted({w(v) for v in b & k})}
        if brk[r]:
            witnesses[f"bug path: {r}"] = min(brk[r].values(), key=lambda x: x["length"])
    notes.append("cover mode with a Python twin of the view"
                 + ("" if args.no_harvest else f"; {harvested['facts_beyond_the_reported_one']} facts learned "
                    "from the reported trace beyond the reported one"))
    chart = {
        "bench": args.bench, "approach": "P6",
        "states": sorted({w(v) for v in known}), "initial": sorted({w(v) for v in initial}),
        "edges": sorted([[w(f), a, w(t)] for (f, a, t) in edges]), "marks": marks_out,
        "runs": runner.counter, "seconds": round(time.perf_counter() - t_start, 3), "notes": "; ".join(notes),
    }
    args.out.write_text(json.dumps(chart, indent=1) + "\n")
    if args.runs_out:
        args.runs_out.write_text(json.dumps({
            "namers": namers, "mode": "cover", "harvested": harvested,
            "candidates": {"states": 0, "pairs": 0, "pairs_found": None, "arrows": 0, "marks": 0},
            "found": {"states": len(known), "arrows": len(edges),
                      "marks": sum(len(brk[r]) + len(keep[r]) for r in rules)},
            "runs": runner.log}, indent=1) + "\n")
    if args.witness_out:
        args.witness_out.write_text(json.dumps(witnesses, indent=1) + "\n")
    print(json.dumps({k: chart[k] for k in ("bench", "runs", "seconds")} | {"states": len(chart["states"]), "edges": len(chart["edges"])}))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--view", required=True, help="spock expression over self, or @file")
    ap.add_argument("--view-type", default="Int", help="the view's spock type (default Int)")
    ap.add_argument("--words", required=True, help="JSON object: spock value -> chart words, or @file")
    ap.add_argument("--rules", default=None, help="comma list of rules to mark (default: the model's invariants; '' for none)")
    ap.add_argument("--out", type=Path, required=True, help="the chart JSON to write")
    ap.add_argument("--witness-out", type=Path, default=None)
    ap.add_argument("--runs-out", type=Path, default=None)
    ap.add_argument("--bench", default="")
    ap.add_argument("--batch", type=int, default=32,
                    help="the most probes in one run (default 32; 0: all; 1: one probe per run). spock's compile "
                         "time grows faster than the number of probes, so small batches are faster")
    ap.add_argument("--jobs", type=int, default=1, help="shards run at once")
    ap.add_argument("--names", choices=["own", "first", "dispatch"], default="own",
                    help="own: probe the actions that name steps, without their tail-called actions' steps; "
                         "first: also without the steps of actions that come earlier in next, as spock names a "
                         "step that two actions take after the first; "
                         "dispatch: probe every action that steps (shows the dispatcher pitfall)")
    ap.add_argument("--pairs", action=argparse.BooleanOptionalAction, default=True,
                    help="find the (from, to) pairs first, then probe actions only on the pairs found (default)")
    ap.add_argument("--no-rule-pass", action="store_true",
                    help="probe marks for every rule, without first checking which rules break at all")
    ap.add_argument("--inline-view", action="store_true",
                    help="let spock inline the view in each probe (slow with many probes)")
    ap.add_argument("--args", choices=["site", "type"], default="site",
                    help="site: bind an action's arguments as next's tail calls do (default); "
                         "type: bind every value of each parameter's type")
    ap.add_argument("--cover", action="store_true",
                    help="one probe per kind of fact, each true of the facts the chart has; needs --view-py")
    ap.add_argument("--view-py", type=Path, default=None,
                    help="a Python file with value(state_json) -> words key, the same view as --view")
    ap.add_argument("--no-harvest", action="store_true",
                    help="in cover mode, learn only the fact each run reports, not every step of its trace")
    ap.add_argument("--keep-symmetry", action="store_true")
    ap.add_argument("--spock", default=shutil.which("spock") or "spock")
    ap.add_argument("--workdir", type=Path, default=None)
    ap.add_argument("--notes", default="")
    args = ap.parse_args()

    t_start = time.perf_counter()
    spec = args.spec.resolve()
    text = spec.read_text()
    view = Path(args.view[1:]).read_text().strip() if args.view.startswith("@") else args.view
    words_raw = Path(args.words[1:]).read_text() if args.words.startswith("@") else args.words
    words: dict[str, str] = json.loads(words_raw)
    keys = list(words)

    actions, models = read_spec(text)
    settings, atoms = resolved(models, args.model)
    init_ref = settings.get("init", "State::init")
    state_ty = init_ref.split("::")[0] if "::" in init_ref else "State"
    next_ref = settings.get("next", f"{state_ty}::next")
    next_name = next_ref.split("::")[-1]
    invariants = list_value(settings.get("invariants"))
    rules = invariants if args.rules is None else [r for r in args.rules.split(",") if r]
    symmetric = set(list_value(settings.get("symmetry")))

    # The atoms the view names become constants: a spec can't name a model's atoms.
    used_atoms = [a for a in atoms if re.search(rf"(?<![\w.:]){re.escape(a)}(?![\w(])", view)]
    view_code = view
    for a in used_atoms:
        view_code = re.sub(rf"(?<![\w.:]){re.escape(a)}(?![\w(])", f"PROBE__ATOM_{a}", view_code)
    notes = []
    model_extra = ["properties = [];", "fairness = [];", "refines = [];", "deadlock = false;"]
    if list_value(settings.get("properties")):
        notes.append("temporal properties not checked: the probes drop properties and fairness")
    if list_value(settings.get("refines")):
        notes.append("refinement not checked: the probes drop refines")
    if list_value(settings.get("constraints")) or list_value(settings.get("step_constraints")):
        notes.append("states the constraints exclude are charted: spock checks them and the steps into them, "
                     "and explores no step out of them")
    for a in used_atoms:
        model_extra.append(f"const PROBE__ATOM_{a} = {a};")
    if symmetric and (used_atoms and not args.keep_symmetry):
        model_extra.append("symmetry = [];")
        notes.append(f"symmetry over {sorted(symmetric)} dropped: the view names {used_atoms}")

    # Actions that name steps: reached from next by tail calls, with a step of their own.
    reach, todo = set(), [next_name]
    while todo:
        a = todo.pop()
        if a in reach or a not in actions:
            continue
        reach.add(a)
        todo.extend(actions[a].tail_calls)

    def closure(a: str) -> set[str]:
        seen, stack = set(), list(actions[a].tail_calls)
        while stack:
            c = stack.pop()
            if c in seen or c not in actions:
                continue
            seen.add(c)
            stack.extend(actions[c].tail_calls)
        return seen

    # How next calls each action: the binders around each tail call on the way from next,
    # and the arguments, so a probe tries only the arguments next can pass.
    contexts: dict[str, list[tuple[list[str], list[str]]]] = {next_name: [([], [])]}
    fresh = iter(range(10**6))

    def subst(expr: str, names: dict[str, str]) -> str:
        expr = re.sub(r"\bself\b", "s", expr)
        for old, new in names.items():
            expr = re.sub(rf"(?<![\w.:]){re.escape(old)}(?![\w])", new, expr)
        return expr

    work = [next_name]
    while work:
        d = work.pop(0)
        if d not in actions:
            continue
        for (binders, dargs) in list(contexts[d]):
            pmap = {pn: f"({e})" for (pn, _), e in zip(actions[d].params, dargs)}
            for callee, local, cargs in actions[d].sites:
                names = dict(pmap)
                out = list(binders)
                for b in local:
                    m = re.match(r"^\s*(\w+)\s*(:|\bin\b)\s*(.*)$", b, re.S)
                    if not m:
                        out.append(subst(b, names))
                        continue
                    new = f"{m.group(1)}__{next(fresh)}"
                    rhs = subst(m.group(3), names)
                    names[m.group(1)] = new
                    out.append(f"{new} {m.group(2)} {rhs}")
                ctx = (out, [subst(e, names) for e in cargs])
                if callee in actions and ctx not in contexts.setdefault(callee, []):
                    if len(contexts[callee]) < 16:
                        contexts[callee].append(ctx)
                        work.append(callee)

    def any_steps(a: Action, nxt: str = "next") -> str:
        if args.args == "site" and contexts.get(a.name):
            alts = []
            for binders, cargs in contexts[a.name]:
                st = f"steps_to(s.{a.name}({', '.join(cargs)}), {nxt})"
                alts.append(f"(exists {', '.join(binders)} {{ {st} }})" if binders else st)
            return alts[0] if len(alts) == 1 else "(" + " || ".join(alts) + ")"
        if a.params:
            binders = ", ".join(f"p__{n}: {t}" for n, t in a.params)
            call = ", ".join(f"p__{n}" for n, _ in a.params)
            return f"(exists {binders} {{ steps_to(s.{a.name}({call}), {nxt}) }})"
        return f"steps_to(s.{a.name}(), {nxt})"

    # next's actions in the order spock generates their steps (ignoring how arguments interleave).
    order: list[str] = []

    def dfs(a: str) -> None:
        if a in order or a not in actions:
            return
        order.append(a)
        for c in actions[a].tail_calls:
            dfs(c)

    dfs(next_name)
    if args.names in ("own", "first"):
        # A pure dispatcher (tail calls and no state literal of its own) names no step. An
        # action without tail calls names its steps however it builds them.
        namers = sorted(a for a in reach if actions[a].has_self
                        and (actions[a].own_step or not actions[a].tail_calls))
    else:
        namers = sorted(a for a in reach if actions[a].has_self and a != next_name)
    for a in namers:
        if args.args == "site" and contexts.get(a):
            continue
        for _, t in actions[a].params:
            if t.strip() == "Int":
                raise SystemExit(f"action {a} has an Int parameter: `exists p: Int` can't be probed")
    own_expr = {}
    for a in namers:
        expr = any_steps(actions[a])
        inner = closure(a) if args.names in ("own", "first") else set()
        excl = [any_steps(actions[c]) for c in sorted(inner) if actions[c].has_self]
        if excl:
            expr = f"({expr} && !({' || '.join(excl)}))"
        own_expr[a] = expr
    if args.names == "first":
        # A step two actions take is named after the one spock generates first.
        first_expr = {}
        for a in namers:
            earlier = [own_expr[b] for b in order[: order.index(a)] if b in namers]
            first_expr[a] = f"({own_expr[a]} && !({' || '.join(earlier)}))" if earlier else own_expr[a]
        own_expr = first_expr

    header = text + "\n\n// ---- probes (generated by probe_chart.py) ----\n"
    for a in used_atoms:
        header += f"const PROBE__ATOM_{a}: {atoms[a]};\n"
    if args.inline_view:
        header += f"impl {state_ty} {{\n    fn probe__view(self) -> {args.view_type} {{\n        {view_code}\n    }}\n}}\n"
        V = "probe__view()"
    else:
        # A recursive function is compiled once, as a subroutine; spock inlines any other one
        # in every probe, and its compile time grows faster than the number of probes.
        header += (f"impl {state_ty} {{\n    fn probe__view(self, d__: Int) -> {args.view_type} {{\n"
                   f"        if d__ > 0 {{ self.probe__view(d__ - 1) }} else {{\n        {view_code}\n        }}\n    }}\n}}\n")
        V = "probe__view(0)"

    workdir = args.workdir or Path(tempfile.mkdtemp(prefix="probe_chart_"))
    workdir.mkdir(parents=True, exist_ok=True)
    # The files the spec uses sit beside it: copy them beside the probe file. spock reads a
    # `use` from the probe file's directory and refuses a link that leads out of it.
    for f in spec.parent.glob("*.spock"):
        if f != spec:
            copy = workdir / f.name
            if not copy.exists():
                shutil.copyfile(f, copy)
    cache = workdir / "cache"
    runner = Runner(args.spock, spec, args.model, workdir, header, model_extra, args.batch, cache)

    def rule_call(r: str) -> str:
        return f"{r}(s)"

    if args.cover:
        if not args.view_py:
            raise SystemExit("--cover needs --view-py")
        run_cover(args, runner, words, namers, own_expr, rules, actions, state_ty, V, notes, t_start)
        return

    # Phase 1: chart states.
    sprobes = []
    for i, k in enumerate(keys):
        sprobes.append(Probe(f"probe__s{i}", "inv", f"fn probe__s{i}(s: {state_ty}) -> Bool {{ !(s.{V} == {k}) }}", ("state", k)))
    cover = " || ".join(f"s.{V} == {k}" for k in keys)
    sprobes.append(Probe("probe__unmapped", "inv", f"fn probe__unmapped(s: {state_ty}) -> Bool {{ {cover} }}", ("unmapped",)))
    runner.discover("states", sprobes, args.jobs)
    unmapped = sprobes[-1].found
    if unmapped:
        raise SystemExit(f"a reachable state has a view value that --words lacks: {json.dumps(unmapped['trace'][-1]['state'])}")
    reachable = [p.key[1] for p in sprobes[:-1] if p.found]
    initial = [p.key[1] for p in sprobes[:-1] if p.found and len(p.found["trace"]) == 1]

    # Phase 2: arrows and marks. With --pairs, the (from, to) pairs and the marks first,
    # then the actions only on the pairs found.
    # The rules themselves first, as statechart does: a rule that holds in every state
    # marks nothing, and needs no mark probes. Each run that breaks one gives its shortest
    # bug path; it is removed and the model runs again.
    rule_probes = [Probe(r, "inv", "", ("rule", r)) for r in rules]
    if not args.no_rule_pass:
        runner.discover("rules", rule_probes, 1)
        broken = [p.key[1] for p in rule_probes if p.found]
    else:
        broken = list(rules)
    mark_probes = []
    for ri, r in enumerate(rules):
        if r not in broken:
            continue
        for vi, v in enumerate(reachable):
            mark_probes.append(Probe(f"probe__b{ri}_{vi}", "inv",
                                     f"fn probe__b{ri}_{vi}(s: {state_ty}) -> Bool {{ !(s.{V} == {v} && !{rule_call(r)}) }}",
                                     ("breaks", r, v)))
            mark_probes.append(Probe(f"probe__k{ri}_{vi}", "inv",
                                     f"fn probe__k{ri}_{vi}(s: {state_ty}) -> Bool {{ !(s.{V} == {v} && {rule_call(r)}) }}",
                                     ("keeps", r, v)))
    pairs = [(f, t) for f in reachable for t in reachable]
    pair_probes = []
    if args.pairs:
        for i, (f, t) in enumerate(pairs):
            pair_probes.append(Probe(f"probe__p{i}", "step",
                                     f"fn probe__p{i}(s: {state_ty}, next: {state_ty}) -> Bool {{ !(s.{V} == {f} && next.{V} == {t}) }}",
                                     ("pair", f, t)))
        runner.discover("pairs+marks", pair_probes + mark_probes, args.jobs)
        pairs = [p.key[1:] for p in pair_probes if p.found]
    probes2 = []
    n = 0
    for f, t in pairs:
        for a in namers:
            if True:
                code = (
                    f"fn probe__a{n}(s: {state_ty}, next: {state_ty}) -> Bool {{\n"
                    f"    !(s.{V} == {f} && next.{V} == {t} && {own_expr[a]})\n}}"
                )
                probes2.append(Probe(f"probe__a{n}", "step", code, ("edge", f, a, t)))
                n += 1
    if args.pairs:
        runner.discover("arrows", probes2, args.jobs)
        probes2 += mark_probes
    else:
        probes2 += mark_probes
        runner.discover("arrows+marks", probes2, args.jobs)

    w = lambda v: words[v]  # noqa: E731
    edges, witnesses, renamed = set(), {}, []
    for p in probes2:
        if p.key[0] == "edge" and p.found:
            _, f, a, t = p.key
            act = f"{actions[a].owner}::{a}"
            e = (w(f), act, w(t))
            edges.add(e)
            wi = witness(p.found)
            witnesses.setdefault(" | ".join(e), wi)
            last = wi["steps"][-1][0] if wi["steps"] else None
            if last != act:
                renamed.append({"edge": list(e), "witness_last_step": last})
    marks = {}
    for r in rules:
        brk = {p.key[2] for p in probes2 if p.key[0] == "breaks" and p.key[1] == r and p.found}
        kp = {p.key[2] for p in probes2 if p.key[0] == "keeps" and p.key[1] == r and p.found}
        bug = [p for p in probes2 if p.key[0] == "breaks" and p.key[1] == r and p.found]
        marks[r] = {
            "breaks": sorted({w(v) for v in brk - kp}),
            "mayBreak": sorted({w(v) for v in brk & kp}),
        }
        rp = next(p for p in rule_probes if p.key[1] == r)
        if rp.found:
            witnesses[f"bug path: {r}"] = witness(rp.found)
        elif bug:
            shortest = min(bug, key=lambda p: len(p.found["trace"]))
            witnesses[f"bug path: {r}"] = witness(shortest.found)
    seconds = time.perf_counter() - t_start
    if renamed:
        notes.append(f"{len(renamed)} arrows whose witness step spock names after another action "
                     "(two actions reach the same state): " + json.dumps(renamed))
    if args.notes:
        notes.insert(0, args.notes)
    chart = {
        "bench": args.bench,
        "approach": "P6",
        "states": sorted({w(v) for v in reachable}),
        "initial": sorted({w(v) for v in initial}),
        "edges": sorted([list(e) for e in edges]),
        "marks": marks,
        "runs": runner.counter,
        "seconds": round(seconds, 3),
        "notes": "; ".join(notes),
    }
    args.out.write_text(json.dumps(chart, indent=1) + "\n")
    stats = {
        "namers": namers,
        "candidates": {"rules": len(rules) if not args.no_rule_pass else 0, "states": len(sprobes), "pairs": len(pair_probes), "pairs_found": len(pairs) if args.pairs else None,
                       "arrows": sum(1 for p in probes2 if p.key[0] == "edge"),
                       "marks": sum(1 for p in probes2 if p.key[0] != "edge")},
        "found": {"rules_broken": len([p for p in rule_probes if p.found]), "states": len(reachable), "arrows": len(edges),
                  "marks": sum(1 for p in probes2 if p.key[0] != "edge" and p.found)},
        "runs": runner.log,
    }
    if args.runs_out:
        args.runs_out.write_text(json.dumps(stats, indent=1) + "\n")
    if args.witness_out:
        args.witness_out.write_text(json.dumps(witnesses, indent=1) + "\n")
    print(json.dumps({k: chart[k] for k in ("bench", "runs", "seconds")} | {"states": len(chart["states"]), "edges": len(chart["edges"])}))


if __name__ == "__main__":
    main()
