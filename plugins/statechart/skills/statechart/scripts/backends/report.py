"""Write report.md."""

from __future__ import annotations

from dataclasses import dataclass

import js
from backends.mermaid import chart_key
from ir import (
    RERUN_STATES,
    AssumptionCheck,
    Bug,
    Chart,
    CheckResult,
    StoryStep,
    has_section,
    list_text,
    must,
    rule_key,
)


@dataclass(eq=False)
class _Told:
    step: str | None
    state: str


def _steps_of(story: list[StoryStep]) -> list[_Told]:
    path: list[_Told] = []
    for s in story:
        parts = [
            (f"{name} " if name else "") + " / ".join(names) for name, names in s.state.items()
        ]
        path.append(_Told(s.step, ", ".join(parts)))
    return path


def _forever(loop: list[_Told], stutters: bool | None) -> str:
    runs = list(dict.fromkeys(f'"{p.state}"' for p in loop))
    if stutters:
        return f"The run stops in {runs[0]} forever."
    if len(runs) == 1:
        return f"The run stays in {runs[0]} forever."
    return f"The run loops through {list_text(runs)} forever."


def _fenced(text: str) -> str:
    return "\n".join(["```", text, "```"])


def _states(n: int) -> str:
    return f"{n:,}"


def _unchecked_tail(ac: AssumptionCheck, target: str, who: str) -> str:
    names = list_text(ac.not_checked)
    if ac.cut:
        return (
            f"Without {target}, {who} reached the {_states(RERUN_STATES)}-state bound "
            f"before checking {names}."
        )
    if ac.stop:
        return (
            f"Without {target}, {who} stopped with exit {js.string(ac.stop.status)} "
            f"before checking {names}."
        )
    return f"Without {target}, {names} could not be checked."


def report(
    result: CheckResult,
    found: list[Bug],
    chart: Chart | None,
    stories: dict[Bug, list[StoryStep]],
    witness_story: list[StoryStep] | None = None,
) -> str:
    spec = result.spec
    who = result.checker
    graph = result.graph
    paths = result.paths
    states = result.states
    drawing = result.drawing
    size = 0
    arrows = 0
    for r in chart.regions if chart else []:
        size += len(r.states)
        arrows += len(r.steps)

    def includes(n: int) -> str:
        return f", and the chart includes {'it' if n == 1 else 'them'}" if chart else ""

    projected = result.projected
    if projected is not None:
        past = projected.raw.past
        excluded = projected.raw.excluded
        reached_states = projected.raw.states
        reached_steps = projected.raw.steps
    else:
        past = 0
        past_steps = 0
        excluded = 0
        for s in graph.states.values():
            if s.excluded:
                excluded += 1
            elif s.past:
                past += 1
        for t in graph.steps:
            if must(graph.states, t.to).past:
                past_steps += 1
        reached_states = len(graph.states) - past - excluded
        reached_steps = len(graph.steps) - past_steps

    if paths is not None:
        budget = result.chart_budget
        w_path = result.witness_path
        if chart and w_path and found:
            drawn = (
                f"the chart draws the bug paths and the witness for {w_path.name}: "
                f"{size} states and {arrows} arrows"
            )
        elif chart and w_path:
            drawn = f"the chart draws only the witness for {w_path.name}: {size} states and {arrows} arrows"
        elif chart:
            drawn = f"the chart draws only the bug paths: {size} states and {arrows} arrows"
        else:
            drawn = "the command wrote no chart.mmd"
        if result.projected_overflow is not None:
            summary = (
                f"{who} reached {_states(states.distinct)} states, and the view produced more than "
                f"the projected chart limit of {_states(result.projected_overflow)} states, so "
                f"{drawn}."
            )
        else:
            reached = (
                f"{_states(states.distinct)} states, more than"
                if states.complete and not states.cut and states.distinct > budget
                else "more states than"
            )
            summary = f"{who} reached {reached} the chart budget of {_states(budget)}, so {drawn}."
    else:
        summary = (
            f"{who} reached {reached_states} states and "
            f"{reached_steps} steps. The chart draws {size} states and "
            f"{arrows} arrows."
        )
    out = [f"# {spec.module}", "", summary]
    if drawing:
        out.append(
            f"{who} stopped the drawing run with exit {js.string(drawing.status)}, so the chart draws only "
            "the states that it reached before it stopped."
        )
    if paths is None and not drawing and reached_states == 0:
        out.append(
            f"Every initial state is outside the constraints, so {who} explores none of them."
            if states.initial
            else f"{who} found no state that satisfies Init, so no state can break a rule."
        )
    if past:
        ends = (
            "1 state outside the constraints ends"
            if past == 1
            else f"{past} states outside the constraints each end"
        )
        out.append(
            f"{ends} a rule's path{includes(past)}. {who} checks the rules in a state outside the "
            "constraints, but it does not explore past it."
        )
    if excluded:
        ends = (
            "1 step that the constraints exclude ends"
            if excluded == 1
            else f"{excluded} steps that the constraints exclude each end"
        )
        out.append(
            f"{ends} a rule's path{includes(excluded)}. {who} checks the rules after such a step, "
            "but it does not take the step."
        )
    unseen = chart.unseen if chart else None
    marked = chart is not None and any(s.breaks for r in chart.regions for s in r.states)
    if chart and unseen and (unseen.rules or marked):
        if paths is None and not drawing:
            out.append(
                "The chart draws a state outside the constraints, or a step that they exclude, "
                "only when it ends a rule's path, and then only that path's step into it."
            )
        if unseen.rules:
            out.append(
                "The marks show only where the drawn states break a rule, so a state with no mark "
                f"can still break {list_text(unseen.rules, 'or')}."
            )
        if unseen.capped and marked:
            out.append(
                "A chart state can stand for states that the chart does not draw, so a mark says "
                "at most that a rule breaks in some cases."
            )
        if marked and len(chart.regions) > 1:
            out.append(
                "In each region, a state can have a mark even if no rule breaks in some of its "
                "combinations with the other regions."
            )
    if chart and chart.inside:
        out.append(f"The chart does not draw {chart.inside} steps that stay in one chart state.")
    if chart and chart.quiet:
        out.append(f"The view hides {chart.quiet} steps, so the chart does not draw them.")
    for v in result.rules:
        if (
            paths is None
            and not drawing
            and v.rule.kind == "deadlock"
            and v.outcome == "broken"
            and has_section(spec, "CONSTRAINT", "ACTION_CONSTRAINT")
        ):
            out.append(
                f"The chart marks only the deadlock that {who} reports. Under a CONSTRAINT or an "
                "ACTION_CONSTRAINT, a state with no step in the chart can still have steps that "
                f"the constraints leave out, and {who} does not count it as a deadlock."
            )
    if chart and chart.lie:
        out.append(f"{chart.lie} So the chart draws parent states in place of regions.")
    out.extend(chart.notes if chart else [])
    merged = [k for k in ("VIEW", "SYMMETRY") if has_section(spec, k)]
    if chart and merged:
        out.append(
            f"With {list_text(merged)}, {who} keeps one representative for each group of states "
            "that it counts as the same. An arrow can lead to the representative rather than to "
            "the state that the step reaches."
        )
    key = chart_key(chart) if chart else []
    if key:
        out.extend(["", "## Chart key"])
        out.extend(f"- {look}: {meaning}" for look, meaning in key)
    for bug in found:
        steps = f"{len(bug.path)} step{'' if len(bug.path) == 1 else 's'}"
        out.extend(["", f"## {bug.rule.name} breaks"])
        out.append(
            f"{who}'s counterexample is in tlc-{bug.rule.name}.out. It has {steps}:"
            if bug.rule.kind == "property"
            else f"The shortest path has {steps}:"
        )
        path = _steps_of(must(stories, bug))
        for i, p in enumerate(path):
            out.append(f"{i}. {f'{p.step}: ' if p.step else ''}{p.state}")
        if bug.loop is not None:
            out.append(_forever(path[bug.loop :], bug.stutters))
    drawn_rules = {rule_key(b.rule) for b in found}
    holds: list[str] = []
    unchecked: list[str] = []
    for v in [*result.rules, *result.properties]:
        if v.outcome == "holds":
            holds.append(v.rule.name)
        elif v.outcome == "not checked":
            unchecked.append(v.rule.name)
        elif v.messages and rule_key(v.rule) not in drawn_rules:
            out.extend(
                [
                    "",
                    f"## {v.rule.name} breaks",
                    f"{who} found a counterexample. It is in tlc-{v.rule.name}.out.",
                ]
            )
    if holds:
        out.extend(["", "## Rules that hold", ", ".join(holds)])
    if unchecked:
        out.extend(["", "## Rules not checked", ", ".join(unchecked)])
    these = "this rule" if len(unchecked) == 1 else "these rules"
    if unchecked and states.cut:
        out.append(
            f"After the first break, each {who} run stops at {_states(RERUN_STATES)} distinct "
            f"states. A run reached that bound before it checked {these} in every state."
        )
    stop = result.stop
    if stop:
        if unchecked:
            out.append(
                f"{who} stopped with exit {js.string(stop.status)} before it checked {these}:"
            )
        else:
            out.extend(
                ["", f"## {who} stopped", f"{who} stopped with exit {js.string(stop.status)}:"]
            )
        out.append(_fenced(stop.message))
    for p in result.properties:
        if p.outcome == "holds" and p.initial_only:
            out.append(
                f"{who} checked {p.rule.name} only in the initial states, because it has no [], "
                "<>, or ~>. List it as an INVARIANT to check every state."
            )
    if result.witness:
        w = result.witness
        out.extend(["", f"## Witness: {w.name}"])
        if w.status == "found" and witness_story:
            w_steps = _steps_of(witness_story)
            n_steps = max(len(w_steps) - 1, 0)
            out.append(f"The shortest witness has {n_steps} step{'' if n_steps == 1 else 's'}:")
            for i, p in enumerate(w_steps):
                out.append(f"{i}. {f'{p.step}: ' if p.step else ''}{p.state}")
        elif w.status == "cut":
            out.append(
                f"{who} reached the {_states(RERUN_STATES)}-state bound before reaching {w.name}."
            )
        elif w.status == "unreachable":
            out.append(f"No reachable state satisfies {w.name}.")
        elif w.stop:
            out.append(
                f"{who} stopped with exit {js.string(w.stop.status)} while searching for {w.name}:"
            )
            out.append(_fenced(w.stop.message))
    if result.assumptions:
        out.extend(["", "## Assumptions"])
        for ac in result.assumptions:
            target = ac.names[0] if len(ac.names) == 1 else f"{list_text(ac.names)} together"
            if ac.broken:
                verb = "holds" if len(ac.broken) == 1 else "hold"
                line = f"- {list_text(ac.broken)} {verb} only under {target}."
                if ac.not_checked:
                    line += f" {_unchecked_tail(ac, target, who)}"
                out.append(line)
            elif ac.not_checked:
                out.append(f"- {_unchecked_tail(ac, target, who)}")
            else:
                out.append(f"- Every holding rule still holds without {target}.")
            if ac.stop:
                out.append(_fenced(ac.stop.message))
    return "\n".join(out)
