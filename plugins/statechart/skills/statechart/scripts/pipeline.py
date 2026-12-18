"""From TLC's results to the files that the command writes."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from backends.mermaid import chart_markdown, mermaid_lines
from backends.plain_text import plain_text
from backends.report import report
from ir import (
    PART,
    Answers,
    Bug,
    Chart,
    CheckedView,
    CheckResult,
    Graph,
    Labels,
    StoryStep,
    Unseen,
    View,
    Walk,
    has_section,
    rule_key,
)
from passes.label import as_parents, ask, label_graph, stories_of, witness_story_of
from passes.lift import lift
from passes.loop_check import loop_check
from passes.reach import bugs, draw_order, walk
from passes.region_check import regions_lie
from passes.regions import draw_regions


def _in_parts(lines: list[str]) -> Iterator[str]:
    start = 0
    size = 0
    for i, line in enumerate(lines):
        size += len(line) + 1
        if size > PART or i == len(lines) - 1:
            yield ("\n" if start else "") + "\n".join(lines[start : i + 1])
            start = i + 1
            size = 0


def _compile_chart(
    graph: Graph,
    walked: Walk,
    answers: Answers,
    view: View,
    found: list[Bug],
    unseen: Unseen | None,
) -> tuple[Chart, Labels]:
    order, rank = draw_order(walked)

    def draw(ans: Answers) -> tuple[Labels, Chart]:
        labels = label_graph(graph, walked, ans, rank, found)
        return labels, draw_regions(walked, labels, order, found, view, unseen)

    first_labels, first_chart = draw(answers)
    lie = regions_lie(first_chart.regions, first_labels, walked, order)
    labels, chart = draw(as_parents(walked, answers)) if lie else (first_labels, first_chart)
    loop_check(chart, labels, walked, found)
    lifted = lift(dataclasses.replace(chart, lie=lie) if lie else chart)
    return lifted, first_labels


def project(
    graph: Graph, walked: Walk, view: View, found: list[Bug], unseen: Unseen | None
) -> tuple[Chart, dict[Bug, list[StoryStep]]]:
    answers = ask(graph, walked, view)
    lifted, first_labels = _compile_chart(graph, walked, answers, view, found, unseen)
    return lifted, stories_of(graph, found, walked, first_labels)


@dataclass(eq=False)
class Compiled:
    report: str
    files: dict[str, Iterable[str | bytes]]
    exit: int


def compile_result(result: CheckResult, view: CheckedView) -> Compiled:
    walked = walk(result.graph)
    unseen: Unseen | None = None
    if result.paths is not None or result.drawing is not None:
        broken = [v.rule.name for v in result.rules if v.outcome == "broken"]
        unseen = Unseen(broken, view.state is not None)
    elif view.state is not None and has_section(result.spec, "CONSTRAINT", "ACTION_CONSTRAINT"):
        # The chart draws a state past the constraints only at a path's end, so a chart state can
        # stand for checked states that it does not draw. TLC reports each such state that breaks
        # a rule, so only those rules can break in a state with no mark.
        unseen = Unseen(result.undrawn, True)
    chart: Chart | None
    stories: dict[Bug, list[StoryStep]]
    witness_story: list[StoryStep] | None = None
    if result.projected is not None:
        projected = result.projected
        found = list(projected.bugs)
        answers = projected.answers
        assert answers is not None
        lifted, _ = _compile_chart(result.graph, walked, answers, view, found, unseen)
        chart = dataclasses.replace(lifted, inside=projected.inside, quiet=projected.quiet)
        stories = projected.stories
        witness_story = projected.witness_story
    else:
        found = sorted(
            result.paths if result.paths is not None else bugs(result.graph, walked),
            key=lambda b: len(b.path),
        )
        for p in result.properties:
            if p.bug:
                found.append(
                    Bug(p.rule, p.bug.start, p.bug.path, loop=p.bug.loop, stutters=p.bug.stutters)
                )
        if found or result.witness_path or result.paths is None:
            chart, stories = project(result.graph, walked, view, found, unseen)
        else:
            chart, stories = None, {}
        witness_story = witness_story_of(result.witness, view)
    text = report(result, found, chart, stories, witness_story)
    files: dict[str, Iterable[str | bytes]] = {}
    if chart:
        files["chart.mmd"] = _in_parts(mermaid_lines(chart))
        files["chart.md"] = _in_parts(chart_markdown(chart))
    files["report.md"] = [text]
    files["tlc.out"] = plain_text(result.messages)
    drawn = {rule_key(b.rule) for b in found if b.rule.kind != "property"}
    for v in [*result.rules, *result.properties]:
        if v.outcome == "broken" and v.messages and rule_key(v.rule) not in drawn:
            files[f"tlc-{v.rule.name}.out"] = plain_text(v.messages)
    return Compiled(text, files, result.exit)
