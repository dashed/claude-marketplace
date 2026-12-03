#!/usr/bin/env python3
"""P2 prototype: draw a spock spec's bug paths and witness paths as one Mermaid statechart.

spock stops at the first violation, so the script makes one model for each rule of the
model under test, each inheriting that model and checking only its rule, and one model for
each witness predicate W, whose only invariant is !W. It runs `spock check --json` on each,
maps every state of each trace through a Python view, and merges the paths into one chart,
as statechart's paths mode does with TLC's counterexamples.

Standard library only. Usage:

    python3 path_chart.py SPEC --model NAME --view VIEW.py [--witness NAME=EXPR ...]
        [--prelude TEXT] [--model-extra TEXT] [--out DIR] [--bench ID] [--spock BIN]

EXPR is a spock Bool expression over `s`, the state, such as `s.done.len() == JOBS`, or
the name of a method of the state, such as `State::all_done`. --prelude adds declarations
to the generated file (such as `const W1: Worker;`), and --model-extra adds settings to
each generated model (such as `const W1 = w1;`), for witnesses that name a model's atoms.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any

_COMMENT = re.compile(r"//[^\n]*")
_MODEL = re.compile(r"\bmodel\s+([A-Za-z_]\w*)\s*\{")
_OPEN = "([{"
_CLOSE = ")]}"


class PathChartError(Exception):
    pass


# ---------------------------------------------------------------------------------------
# Reading the model block


def _matching(text: str, start: int) -> int:
    """Index just past the bracket that closes the one at text[start]."""
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c in _OPEN:
            depth += 1
        elif c in _CLOSE:
            depth -= 1
            if depth == 0:
                return i + 1
    raise PathChartError("unbalanced brackets in the spec")


def _split(text: str, sep: str) -> list[str]:
    """Split at `sep` where no bracket is open."""
    parts: list[str] = []
    depth = 0
    cur: list[str] = []
    for c in text:
        if c in _OPEN:
            depth += 1
        elif c in _CLOSE:
            depth -= 1
        if c == sep and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
    tail = "".join(cur).strip()
    if tail:
        parts.append(tail)
    return [p for p in parts if p]


def read_models(source: str) -> dict[str, list[str]]:
    text = _COMMENT.sub("", source)
    models: dict[str, list[str]] = {}
    for m in _MODEL.finditer(text):
        brace = m.end() - 1
        end = _matching(text, brace)
        models[m.group(1)] = _split(text[brace + 1 : end - 1], ";")
    return models


def settings_of(models: dict[str, list[str]], name: str, seen: tuple[str, ...] = ()) -> dict[str, str]:
    if name not in models:
        raise PathChartError(f"the spec has no model {name}")
    if name in seen:
        raise PathChartError(f"model {name} inherits itself")
    out: dict[str, str] = {}
    for stmt in models[name]:
        if stmt.startswith(".."):
            out.update(settings_of(models, stmt[2:].strip(), (*seen, name)))
            continue
        key, eq, value = stmt.partition("=")
        key = key.strip()
        if not eq or " " in key:  # `type X = ..` and `const X = ..` have a space in the key
            continue
        out[key] = value.strip()
    return out


def _list(value: str | None) -> list[str]:
    if not value:
        return []
    value = value.strip()
    if not (value.startswith("[") and value.endswith("]")):
        raise PathChartError(f"expected a list, got {value!r}")
    return _split(value[1:-1], ",")


@dataclass(frozen=True)
class Rule:
    kind: str  # invariant, step_property, property, deadlock, refines
    name: str


def rules_of(settings: dict[str, str]) -> list[Rule]:
    rules = [Rule("invariant", n) for n in _list(settings.get("invariants"))]
    rules += [Rule("step_property", n) for n in _list(settings.get("step_properties"))]
    rules += [Rule("property", n) for n in _list(settings.get("properties"))]
    if settings.get("deadlock", "true") != "false":
        rules.append(Rule("deadlock", "deadlock"))
    if _list(settings.get("refines")):
        rules.append(Rule("refines", "refines " + ", ".join(_list(settings.get("refines")))))
    return rules


def state_type(settings: dict[str, str]) -> str:
    init = settings.get("init", "")
    return init.split("::")[0] if "::" in init else "State"


# ---------------------------------------------------------------------------------------
# Generating and running the models


@dataclass
class Job:
    model: str
    kind: str  # rule or witness
    rule: Rule | None = None
    witness: str | None = None


def generate(source: str, base: str, settings: dict[str, str], witnesses: list[tuple[str, str]],
             prelude: str, extra: str) -> tuple[str, list[Job]]:
    stype = state_type(settings)
    rules = rules_of(settings)
    has_refines = bool(_list(settings.get("refines")))
    lines = ["", "// Generated by path_chart.py.", prelude.strip()]
    jobs: list[Job] = []

    def model(name: str, inv: str = "", sp: str = "", prop: str = "", deadlock: bool = False,
              refines: bool = False) -> str:
        body = [f"    ..{base};"]
        if extra.strip():
            body.append(f"    {extra.strip()}")
        body += [
            f"    invariants = [{inv}];",
            f"    step_properties = [{sp}];",
            f"    properties = [{prop}];",
        ]
        if not deadlock:
            body.append("    deadlock = false;")
        if has_refines and not refines:
            body.append("    refines = [];")
        return "model " + name + " {\n" + "\n".join(body) + "\n}"

    for i, rule in enumerate(rules):
        name = f"__pc_rule_{i}"
        if rule.kind == "invariant":
            lines.append(model(name, inv=rule.name))
        elif rule.kind == "step_property":
            lines.append(model(name, sp=rule.name))
        elif rule.kind == "property":
            lines.append(model(name, prop=rule.name))
        elif rule.kind == "deadlock":
            lines.append(model(name, deadlock=True))
        else:
            lines.append(model(name, refines=True))
        jobs.append(Job(name, "rule", rule=rule))
    for k, (wname, expr) in enumerate(witnesses):
        if re.fullmatch(r"(\w+::)?\w+", expr):
            expr = f"s.{expr.split('::')[-1]}()"
        fn = f"__pc_not_w{k}"
        lines.append(f"fn {fn}(s: {stype}) -> Bool {{ !({expr}) }}")
        name = f"__pc_witness_{k}"
        lines.append(model(name, inv=fn))
        jobs.append(Job(name, "witness", witness=wname))
    return source.rstrip() + "\n" + "\n\n".join(x for x in lines if x is not None) + "\n", jobs


@dataclass
class Run:
    job: Job
    report: dict[str, Any] | None
    exit: int
    seconds: float
    stderr: str


RERUN_STATES = 100_000  # statechart's bound on each run after the first break


def run_one(spock: str, gen: str, job: Job, cache_dir: str | None, bound: int | None = None) -> Run:
    cmd = [spock, "check", gen, "--model", job.model, "--json"]
    cmd += ["--cache-dir", cache_dir] if cache_dir else ["--no-cache"]
    if bound is not None:
        cmd += ["--max-distinct", str(bound)]
    t0 = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True, check=False)
    dt = time.perf_counter() - t0
    report: dict[str, Any] | None
    try:
        report = json.loads(r.stdout) if r.stdout.strip() else None
    except json.JSONDecodeError:
        report = None
    return Run(job, report, r.returncode, dt, r.stderr)


def run_all(spock: str, gen: str, jobs: list[Job], cache_dir: str | None) -> list[Run]:
    return [run_one(spock, gen, job, cache_dir) for job in jobs]


def eliminate(source: str, base: str, settings: dict[str, str], witnesses: list[tuple[str, str]],
              prelude: str, extra: str, spock: str, gen: str, cache_dir: str | None
              ) -> tuple[list[Run], str, list[str]]:
    """statechart's loop. First every rule in one model, unbounded; drop the rule that spock
    reports and check again, each rerun bounded at RERUN_STATES, until the model holds or
    spock reports something no setting turns off. Then the witnesses the same way, unbounded
    when the rules' last run explored every state, and bounded otherwise."""
    stype = state_type(settings)
    has_refines = bool(_list(settings.get("refines")))
    lines = [source.rstrip(), "", "// Generated by path_chart.py --eliminate.", prelude.strip()]
    pending = [r for r in rules_of(settings)]
    wfn: dict[str, str] = {}
    for k, (wname, expr) in enumerate(witnesses):
        if re.fullmatch(r"(\w+::)?\w+", expr):
            expr = f"s.{expr.split('::')[-1]}()"
        fn = f"__pc_not_w{k}"
        lines.append(f"fn {fn}(s: {stype}) -> Bool {{ !({expr}) }}")
        wfn[fn] = wname
    pending_w = list(wfn)
    runs: list[Run] = []
    unchecked: list[str] = []
    counter = [0]

    def check(rules: list[Rule], wits: list[str], bound: int | None) -> Run:
        inv = [r.name for r in rules if r.kind == "invariant"] + wits
        sp = [r.name for r in rules if r.kind == "step_property"]
        prop = [r.name for r in rules if r.kind == "property"]
        body = [f"    ..{base};"] + ([f"    {extra.strip()}"] if extra.strip() else []) + [
            f"    invariants = [{', '.join(inv)}];", f"    step_properties = [{', '.join(sp)}];",
            f"    properties = [{', '.join(prop)}];"]
        if not any(r.kind == "deadlock" for r in rules):
            body.append("    deadlock = false;")
        if has_refines and not any(r.kind == "refines" for r in rules):
            body.append("    refines = [];")
        name = f"__pc_elim_{counter[0]}"
        counter[0] += 1
        lines.append("model " + name + " {\n" + "\n".join(body) + "\n}")
        with open(gen, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        run = run_one(spock, gen, Job(name, "final"), cache_dir, bound)
        runs.append(run)
        return run

    complete = False
    first = True
    while True:
        run = check(pending, [], None if first else RERUN_STATES)
        first = False
        oc = run.report["outcome"] if run.report else {"kind": "error"}
        kind, got = oc["kind"], oc.get("name")
        if kind == "ok":
            complete = True
            break
        if kind in ("error", "assumption"):
            unchecked += [r.name for r in pending]
            break
        match = [r for r in pending if (r.kind == "deadlock" and kind == "deadlock")
                 or (r.kind == kind and r.name == got)]
        if not match and kind == "step_property":
            match = [r for r in pending if r.kind == "refines" and r.name == got]
        if not match:
            run.job = Job(run.job.model, "rule", rule=Rule(kind, got or kind))
            unchecked += [r.name for r in pending]  # e.g. a range type: no setting turns it off
            break
        run.job = Job(run.job.model, "rule", rule=match[0])
        pending.remove(match[0])
        if not pending:
            break
    while pending_w:
        run = check([], pending_w, None if complete else RERUN_STATES)
        oc = run.report["outcome"] if run.report else {"kind": "error"}
        got = oc.get("name")
        if oc["kind"] == "ok":
            break
        if got not in wfn:
            unchecked += [f"witness {wfn[w]}" for w in pending_w]
            break
        run.job = Job(run.job.model, "witness", witness=wfn[got])
        pending_w.remove(got)
    return runs, "\n".join(lines) + "\n", unchecked


# ---------------------------------------------------------------------------------------
# Paths, the view, and the chart


def key_of(state: Any) -> str:
    return json.dumps(state, sort_keys=True, separators=(",", ":"))


@dataclass
class Path:
    kind: str  # bug, lasso, witness
    name: str  # the rule or the witness
    keys: list[str]
    actions: list[tuple[str, list[Any]]]  # the step into keys[i], for i >= 1
    loop_to: int | None = None
    loop_action: tuple[str, list[Any]] | None = None  # None: the behavior stutters forever


@dataclass
class Graph:
    states: dict[str, Any] = field(default_factory=dict)
    starts: set[str] = field(default_factory=set)
    steps: dict[tuple[str, str, str, str], tuple[str, str, str]] = field(default_factory=dict)
    ends: dict[str, set[str]] = field(default_factory=dict)  # model state -> rules it breaks
    paths: list[Path] = field(default_factory=list)


def add_path(g: Graph, kind: str, name: str, report: dict[str, Any]) -> Path:
    trace = report.get("trace") or []
    if not trace:
        raise PathChartError(f"{name}: spock gave no trace")
    keys: list[str] = []
    actions: list[tuple[str, list[Any]]] = []
    for i, step in enumerate(trace):
        k = key_of(step["state"])
        g.states.setdefault(k, step["state"])
        if i == 0:
            g.starts.add(k)
        else:
            act = (step.get("action") or "step", step.get("args") or [])
            actions.append(act)
            g.steps.setdefault((keys[-1], act[0], json.dumps(act[1]), k), (keys[-1], act[0], k))
        keys.append(k)
    path = Path(kind, name, keys, actions)
    if "back_to" in report and report["back_to"] is not None:
        path.loop_to = int(report["back_to"])
        back = report.get("back_step")
        if back:
            path.loop_action = (back.get("action") or "step", back.get("args") or [])
            k = keys[path.loop_to]
            g.steps.setdefault((keys[-1], path.loop_action[0], json.dumps(path.loop_action[1]), k),
                               (keys[-1], path.loop_action[0], k))
    if kind == "bug":
        g.ends.setdefault(keys[-1], set()).add(name)
    g.paths.append(path)
    return path


def load_view(file: str) -> Any:
    spec = importlib.util.spec_from_file_location("path_chart_view", os.path.abspath(file))
    if spec is None or spec.loader is None:
        raise PathChartError(f"cannot load the view {file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "state", None)):
        raise PathChartError("the view must define state(v)")
    return module


def short(action: str) -> str:
    return action.split("::")[-1]


def esc(text: str) -> str:
    return text.replace('"', "#quot;").replace(";", "#59;").replace(":", "#58;")


@dataclass
class Chart:
    states: list[str]
    initial: list[str]
    edges: list[tuple[str, str, str]]  # view(from), action, view(to), full state changes
    inside: int  # distinct steps that stay in one chart state
    marks: dict[str, dict[str, list[str]]]
    bug_states: set[str]


def project(g: Graph, view: Any) -> tuple[Chart, dict[str, str]]:
    label = {k: str(view.state(v)) for k, v in g.states.items()}
    states = sorted(set(label.values()))
    initial = sorted({label[k] for k in g.starts})
    edges: set[tuple[str, str, str]] = set()
    inside = 0
    for (frm, action, _args, to), _ in g.steps.items():
        if frm == to:
            continue
        e = (label[frm], action, label[to])
        edges.add(e)
        if e[0] == e[2]:
            inside += 1
    # statechart's paths-mode marks: a chart state breaks a rule when every drawn model state
    # behind it ends that rule's path, and may break it when some do.
    marks: dict[str, dict[str, list[str]]] = {}
    by_label: dict[str, list[str]] = {}
    for k, lab in label.items():
        by_label.setdefault(lab, []).append(k)
    rules = sorted({r for rs in g.ends.values() for r in rs})
    for r in rules:
        brk, may = [], []
        for lab, ks in sorted(by_label.items()):
            hit = [k for k in ks if r in g.ends.get(k, set())]
            if hit and len(hit) == len(ks):
                brk.append(lab)
            elif hit:
                may.append(lab)
        marks[r] = {"breaks": brk, "mayBreak": may}
    bug_states = {label[k] for p in g.paths if p.kind in ("bug", "lasso") for k in p.keys}
    return Chart(states, initial, sorted(edges), inside, marks, bug_states), label


def mermaid(chart: Chart, title: str | None) -> str:
    ids = {s: f"s{i}" for i, s in enumerate(chart.states)}
    out: list[str] = []
    if title:
        out += ["---", f"title: {json.dumps(title)}", "---"]
    out.append("stateDiagram-v2")
    breaks = {s: r for r, m in chart.marks.items() for s in m["breaks"]}
    may = {s: r for r, m in chart.marks.items() for s in m["mayBreak"]}
    legend: list[tuple[str, str]] = []
    if breaks:
        legend.append(("Breaks " + " or ".join(sorted({short(r) for r in breaks.values()})), "breaks"))
    if may:
        legend.append(("Breaks " + " or ".join(sorted({short(r) for r in may.values()})) + " in some cases", "mayBreak"))
    if chart.bug_states:
        legend.append(("On a bug path", "bugPath"))
    if legend:
        out.append('  state "Legend" as legend {')
        out += [f"    lg{i}: {esc(t)}" for i, (t, _) in enumerate(legend)]
        out.append("  }")
        out += [f"  class lg{i} {c}" for i, (_, c) in enumerate(legend)]
    for s in chart.states:
        out.append(f"  {ids[s]}: {esc(s)}")
    for s in chart.initial:
        out.append(f"  [*] --> {ids[s]}")
    merged: dict[tuple[str, str], list[str]] = {}
    for frm, action, to in chart.edges:
        if frm != to:
            merged.setdefault((frm, to), []).append(short(action))
    for (frm, to), acts in merged.items():
        out.append(f"  {ids[frm]} --> {ids[to]}: {esc(' or '.join(sorted(set(acts))))}")
    out.append("  classDef breaks fill:#ffecee,stroke:#e72e3b,stroke-width:2.5px,color:#cd2834")
    out.append("  classDef mayBreak fill:#fff3e6,stroke:#e8730c,stroke-width:2.5px,color:#b85a06")
    out.append("  classDef bugPath stroke-dasharray:4 3")
    for s in chart.states:
        if s in breaks:
            out.append(f"  class {ids[s]} breaks")
        elif s in may:
            out.append(f"  class {ids[s]} mayBreak")
        if s in chart.bug_states:
            out.append(f"  class {ids[s]} bugPath")
    return "\n".join(out) + "\n"


def report_md(spec: str, model: str, runs: list[Run], g: Graph, label: dict[str, str],
              chart: Chart) -> str:
    out = [f"# {os.path.basename(spec)} --model {model}", ""]
    total = sum(r.seconds for r in runs)
    out.append(f"{len(runs)} spock runs, {total:.2f} s. The chart draws {len(chart.states)} states "
               f"and {len(chart.edges)} arrows from {len(g.paths)} paths "
               f"({len(g.states)} model states).")
    if chart.inside:
        out.append(f"The chart does not draw {chart.inside} steps that stay in one chart state.")
    out.append("")
    out.append("| Model | Checks | Outcome | Distinct | Seconds |")
    out.append("|---|---|---|---|---|")
    for r in runs:
        what = (r.job.rule.name if r.job.rule else f"witness {r.job.witness}" if r.job.witness
                else "every rule and witness left")
        oc = r.report.get("outcome", {}) if r.report else {}
        kind = oc.get("kind", f"exit {r.exit}")
        name = oc.get("name")
        outcome = f"{kind} {name}" if name else kind
        distinct = r.report.get("distinct") if r.report else ""
        out.append(f"| {r.job.model} | {what} | {outcome} | {distinct} | {r.seconds:.3f} |")
    for p in g.paths:
        head = {"bug": "breaks", "lasso": "breaks", "witness": "is reached"}[p.kind]
        out += ["", f"## {p.name} {head}", f"The shortest path has {len(p.actions)} steps:"]
        out.append(f"0. {label[p.keys[0]]}")
        for i, (act, args) in enumerate(p.actions, 1):
            a = short(act) + (f"({', '.join(map(str, args))})" if args else "")
            out.append(f"{i}. {a}: {label[p.keys[i]]}")
        if p.loop_to is not None:
            if p.loop_action is None:
                out.append(f"Then the behavior stops and stays in step {len(p.actions)} forever.")
            else:
                act, args = p.loop_action
                a = short(act) + (f"({', '.join(map(str, args))})" if args else "")
                out.append(f"Then {a} goes back to step {p.loop_to}, and the steps repeat forever.")
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("spec")
    ap.add_argument("--model", required=True)
    ap.add_argument("--view", required=True)
    ap.add_argument("--witness", action="append", default=[], help="NAME=EXPR")
    ap.add_argument("--prelude", default="")
    ap.add_argument("--model-extra", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--bench", default=None)
    ap.add_argument("--notes", default="")
    ap.add_argument("--spock", default=os.environ.get("SPOCK", "spock"))
    ap.add_argument("--cache-dir", default=None, help="use spock's cache in DIR (default: --no-cache)")
    ap.add_argument("--eliminate", action="store_true",
                    help="one model with every rule and witness, rerun without each one reported "
                         "(statechart's loop), in place of one model for each")
    a = ap.parse_args(argv)

    t_start = time.perf_counter()
    source = open(a.spec, encoding="utf-8").read()
    settings = settings_of(read_models(source), a.model)
    witnesses = []
    for w in a.witness:
        name, eq, expr = w.partition("=")
        witnesses.append((name, expr) if eq else (w, w))
    os.makedirs(a.out, exist_ok=True)
    # spock resolves `use` beside the spec, so the generated file goes beside it.
    gen = os.path.join(os.path.dirname(os.path.abspath(a.spec)),
                       f".{os.path.splitext(os.path.basename(a.spec))[0]}.paths.spock")
    gen_text = ""
    unchecked: list[str] = []
    try:
        if a.eliminate:
            runs, gen_text, unchecked = eliminate(source, a.model, settings, witnesses, a.prelude,
                                       a.model_extra, a.spock, gen, a.cache_dir)
        else:
            gen_text, jobs = generate(source, a.model, settings, witnesses, a.prelude, a.model_extra)
            with open(gen, "w", encoding="utf-8") as f:
                f.write(gen_text)
            runs = run_all(a.spock, gen, jobs, a.cache_dir)
    finally:
        with open(os.path.join(a.out, "generated.spock"), "w", encoding="utf-8") as f:
            f.write(gen_text)
        if os.path.exists(gen):
            os.unlink(gen)

    view = load_view(a.view)
    g = Graph()
    problems: list[str] = [f"not checked: {', '.join(unchecked)}"] if unchecked else []
    for r in runs:
        rep = r.report
        if rep is None:
            problems.append(f"{r.job.model}: exit {r.exit}: {r.stderr.strip()[:300]}")
            continue
        kind = rep["outcome"]["kind"]
        if kind == "ok":
            continue
        if kind in ("error", "assumption") or r.job.kind == "final":
            problems.append(f"{r.job.model}: {kind}: {json.dumps(rep['outcome'])}")
            continue
        if r.job.kind == "witness":
            add_path(g, "witness", r.job.witness or "", rep)
            continue
        assert r.job.rule is not None
        got = rep["outcome"].get("name") or kind
        if r.job.rule.kind != "deadlock" and got != r.job.rule.name:
            problems.append(f"{r.job.model}: checks {r.job.rule.name} but spock reports {kind} {got}")
        add_path(g, "lasso" if kind == "property" else "bug", got if kind != "deadlock" else "deadlock", rep)

    chart, label = project(g, view)
    title = getattr(view, "title", None)
    with open(os.path.join(a.out, "chart.mmd"), "w", encoding="utf-8") as f:
        f.write(mermaid(chart, title))
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write(report_md(a.spec, a.model, runs, g, label, chart))
        if problems:
            f.write("\n## Problems\n" + "\n".join(f"- {p}" for p in problems) + "\n")
    with open(os.path.join(a.out, "runs.json"), "w", encoding="utf-8") as f:
        json.dump([{"model": r.job.model, "rule": r.job.rule.name if r.job.rule else None,
                    "witness": r.job.witness, "exit": r.exit, "seconds": round(r.seconds, 4),
                    "outcome": r.report.get("outcome") if r.report else None,
                    "distinct": r.report.get("distinct") if r.report else None,
                    "generated": r.report.get("generated") if r.report else None,
                    "depth": r.report.get("depth") if r.report else None,
                    "unchecked": r.report.get("unchecked") if r.report else None,
                    "trace_len": len(r.report.get("trace") or []) if r.report else None,
                    "back_to": r.report.get("back_to") if r.report else None,
                    "back_step": r.report.get("back_step") if r.report else None}
                   for r in runs], f, indent=1)
    elapsed = time.perf_counter() - t_start
    if a.bench:
        doc = {"bench": a.bench, "approach": "P2", "states": chart.states, "initial": chart.initial,
               "edges": [list(e) for e in chart.edges], "marks": chart.marks, "runs": len(runs),
               "seconds": round(elapsed, 3),
               "notes": (a.notes + " " if a.notes else "") + (
                   f"Paths mode: {len(g.paths)} paths ({', '.join(p.kind + ' ' + p.name for p in g.paths) or 'none'}). "
                   f"Marks use statechart's paths-mode rule: breaks when every drawn model state "
                   f"behind the chart state ends that rule's path. {len(problems)} problems."
                   + (" " + " | ".join(problems) if problems else ""))}
        with open(os.path.join(a.out, f"{a.bench}.chart.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
    print(f"{a.spec} {a.model}: {len(runs)} runs, {sum(r.seconds for r in runs):.3f} s in spock, "
          f"{elapsed:.3f} s total; {len(chart.states)} chart states, {len(chart.edges)} edges, "
          f"{len(g.paths)} paths; problems: {len(problems)}")
    for p in problems:
        print("  problem:", p)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except PathChartError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
