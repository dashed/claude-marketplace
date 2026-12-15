#!/usr/bin/env python3
"""Render a single spock JSON counterexample, CTI, or trace as Mermaid stateDiagram-v2."""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

InputKind = Literal["complete_model", "reconstructed_behavior", "partial_observation"]

_OBSERVATION_KEYS = frozenset({"action", "args", "state"})

_FIXED_WIDTH = frozenset({"u8", "u16", "u32", "u64", "i8", "i16", "i32", "i64"})

_TRACE_KINDS = frozenset({"branching_prefix", "probability_initial"})

# What a successful `possibly` or `possibly_fair` shows, in a report's `witnesses`.
_WITNESS_KINDS = {
    "reachability": "a shortest path from Init to a state it asks for",
    "fair_reachability": "a shortest path from Init to a state it asks for, where a fair run can go on",
}

# The `kind` of a line spock 0.16 writes on stderr under `--json`: never a report.
_STREAM_EVENTS = frozenset({"note", "diagnostic", "error"})

_STOPS_HERE = "spock stops at the first rule it finds broken, so other rules may break too"


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _as_outcome(data: dict[str, Any]) -> dict[str, Any]:
    outcome = data.get("outcome")
    if outcome is None:
        return {}
    if not isinstance(outcome, dict):
        raise TraceError("report 'outcome' must be a JSON object")
    return dict(outcome)


def _json_equal(left: Any, right: Any) -> bool:
    """Compare JSON values with strict type distinction (0 != False, 1 != True)."""
    if type(left) is not type(right):
        return False
    if isinstance(left, list):
        return len(left) == len(right) and all(
            _json_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(_json_equal(left[k], right[k]) for k in left)
    return bool(left == right)


class TraceError(ValueError):
    """Raised when an input trace cannot be parsed or rendered."""


@dataclass(frozen=True)
class TraceNode:
    """One state box (or divergence marker) in the rendered trace diagram."""

    node_id: str
    header: str
    state: dict[str, Any] | None
    note: str | None = None
    breaks: bool = False
    repeats: bool = False


@dataclass(frozen=True)
class TraceEdge:
    """One transition arrow between nodes in the trace diagram."""

    src: str
    dst: str
    label: str | None = None


@dataclass(frozen=True)
class TraceDiagram:
    """Intermediate representation shared across spock JSON modes."""

    nodes: list[TraceNode]
    edges: list[TraceEdge]
    starts_from_init: bool
    comments: list[str]
    input_kind: InputKind = "complete_model"
    init_label: str | None = None
    unchecked: tuple[str, ...] = ()
    stopped_early: bool = False


def _clean_text(text: str) -> str:
    collapsed = " ".join(text.replace("\r", " ").replace("\n", " ").replace("\t", " ").split())
    return collapsed.replace("::", ".")


def _escape_state_piece(text: str) -> str:
    return _clean_text(text).replace('"', "#quot;")


def _mermaid_label(text: str) -> str:
    # Mermaid 10 and 11 fail to parse a colon in an arrow's label or a note.
    return text.replace(":", "#58;")


def _sanitize_inline(text: str) -> str:
    cleaned = _clean_text(text).replace('"', "'").replace(";", ",")
    if cleaned.startswith("#"):
        return f"'{cleaned}"
    return cleaned


def _strip_action_prefix(name: str) -> str:
    stripped = name[len("State::") :] if name.startswith("State::") else name
    return stripped.replace("::", ".")


def format_value(value: Any) -> str:
    """Format a spock JSON value into a compact single-line string."""
    if value is None:
        return "_"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        if (
            value.keys() == {"type", "value"}
            and value["type"] in _FIXED_WIDTH
            and isinstance(value["value"], str)
        ):
            # A fixed-width integer, which spock prints as `254u8`.
            return f"{value['value']}{value['type']}"
        if len(value) == 1:
            key, inner = next(iter(value.items()))
            if isinstance(key, str) and key[:1].isupper():
                if isinstance(inner, dict):
                    fields = ", ".join(f"{k}={format_value(v)}" for k, v in inner.items())
                    return f"{key}({fields})"
                if isinstance(inner, list) and len(inner) > 1:
                    items = ", ".join(format_value(v) for v in inner)
                    return f"{key}({items})"
                return f"{key}({format_value(inner)})"
        pairs = ", ".join(f"{k}: {format_value(v)}" for k, v in value.items())
        return f"{{{pairs}}}"
    if isinstance(value, list):
        if value and all(
            isinstance(item, list) and len(item) == 2 and isinstance(item[0], (str, int, bool))
            for item in value
        ):
            # spock writes a map, a set of pairs and a sequence of pairs alike. Keys that
            # repeat can't be a map's, so those print as pairs, as a relation.
            if len({json.dumps(k) for k, _ in value}) < len(value):
                entries = ", ".join(f"({format_value(k)}, {format_value(v)})" for k, v in value)
            else:
                entries = ", ".join(f"{format_value(k)}: {format_value(v)}" for k, v in value)
            return f"{{{entries}}}"
        items = ", ".join(format_value(item) for item in value)
        return f"[{items}]"
    return str(value)


def format_action(action: Any, args: Any = None, *, default: str = "step") -> str:
    """Format an action name and optional arguments for a Mermaid edge label."""
    if not isinstance(action, str) or not action:
        base = default
    else:
        base = _strip_action_prefix(action)
    if isinstance(args, list) and args:
        rendered_args = ", ".join(format_value(arg) for arg in args)
        return _sanitize_inline(f"{base}({rendered_args})")
    return _sanitize_inline(base)


def _extract_step(step: Any, label: str) -> tuple[dict[str, Any], str | None, Any, Any]:
    if not isinstance(step, dict):
        raise TraceError(f"{label} must be a JSON object")
    raw_state = step.get("state")
    if not isinstance(raw_state, dict):
        raise TraceError(f"{label} is missing a 'state' object")
    raw_action = step.get("action")
    action = raw_action if isinstance(raw_action, str) else None
    return dict(raw_state), action, step.get("args"), step.get("line")


def _optional_step(step: Any) -> tuple[dict[str, Any], str | None, Any] | None:
    if not isinstance(step, dict):
        return None
    raw_state = step.get("state")
    if not isinstance(raw_state, dict):
        return None
    raw_action = step.get("action")
    action = raw_action if isinstance(raw_action, str) else None
    return dict(raw_state), action, step.get("args")


def _format_violation_reason(outcome: dict[str, Any]) -> str:
    kind = outcome.get("kind")
    if kind == "invariant":
        name = _strip_action_prefix(str(outcome.get("name") or "invariant"))
        return f"breaks {name}"
    if kind == "step_property":
        name = _strip_action_prefix(str(outcome.get("name") or "step_property"))
        return f"breaks step property {name}"
    if kind == "property":
        name = _strip_action_prefix(str(outcome.get("name") or "property"))
        return f"breaks property {name}"
    if kind == "deadlock":
        return "deadlock: no enabled action"
    if kind == "error":
        message = str(outcome.get("message") or "error")
        return f"error: {message}"
    return f"outcome: {kind}"


def _format_miss(misses: list[Any]) -> tuple[str, str | None]:
    if not misses or not isinstance(misses[0], dict):
        return ("no matching transition", None)
    miss = misses[0]
    why = miss.get("why")
    if not isinstance(why, dict):
        return ("no matching transition", None)
    why_kind = why.get("kind")
    if why_kind == "not_enabled":
        edge = "not_enabled"
    elif why_kind == "arguments":
        edge = "wrong arguments"
    elif why_kind == "differs":
        diffs = why.get("differences")
        if isinstance(diffs, list) and diffs and isinstance(diffs[0], dict):
            d0 = diffs[0]
            path = str(d0.get("path") or "state")
            seen = format_value(d0.get("seen"))
            spec = format_value(d0.get("spec"))
            edge = f"{path}: seen {seen} != spec {spec}"
        else:
            edge = "state differs from spec"
    else:
        edge = str(why_kind or "diverges")

    extra = f" (+{len(misses) - 1} other miss(es))" if len(misses) > 1 else ""
    note = f"{why_kind}: {edge}{extra}" if why_kind else f"{edge}{extra}"
    return (_sanitize_inline(edge), _sanitize_inline(note))


def _pick_witness(data: dict[str, Any], name: str | None) -> dict[str, Any] | None:
    """The witness named `name`, or the first, from a passing report's `witnesses`."""
    witnesses = data.get("witnesses")
    if witnesses is None:
        if name is not None:
            raise TraceError("--witness picks one of a report's witnesses; this report has none")
        return None
    if not isinstance(witnesses, list) or not all(isinstance(w, dict) for w in witnesses):
        raise TraceError("report 'witnesses' must be a JSON array of objects")
    if not witnesses:
        return None
    if name is None:
        return witnesses[0]
    wanted = _strip_action_prefix(name)
    for witness in witnesses:
        if _strip_action_prefix(str(witness.get("name"))) == wanted:
            return witness
    names = ", ".join(str(w.get("name")) for w in witnesses)
    raise TraceError(f"no witness named {name!r}; the report has {names}")


def _from_check_or_symbolic(data: dict[str, Any], *, witness: str | None = None) -> TraceDiagram:
    steps = data.get("trace")
    outcome = _as_outcome(data)
    kind = outcome.get("kind")
    shown = _pick_witness(data, witness) if (witness is not None or not steps) else None
    if shown is not None:
        return _from_witness(shown)
    if not isinstance(steps, list) or not steps:
        raise TraceError(f"no trace steps to render (outcome: {kind or 'unknown'})")

    is_breaking = kind in {"invariant", "step_property", "property", "deadlock", "error"}
    last_idx = len(steps) - 1
    nodes: list[TraceNode] = []
    edges: list[TraceEdge] = []

    back_to = data.get("back_to")
    if back_to is not None and (not _is_strict_int(back_to) or not (0 <= back_to < len(steps))):
        raise TraceError(f"invalid 'back_to' loop index: {back_to!r}")
    trace_kind = data.get("trace_kind")
    if trace_kind is not None and trace_kind not in _TRACE_KINDS:
        known = ", ".join(sorted(_TRACE_KINDS))
        raise TraceError(f"unknown 'trace_kind' {trace_kind!r}; this script knows {known}")

    def header_of(idx: int) -> str:
        return "Init" if idx == 0 else f"Step {idx}"

    reason = _format_violation_reason(outcome) if is_breaking else None
    if reason is not None and trace_kind == "branching_prefix":
        # The rule is about the paths that can follow the last state, not about this path.
        reason = f"{reason} here: a branching rule, about the paths that can start here"
    elif reason is not None and trace_kind == "probability_initial":
        reason = f"{reason} from here: a probability rule, about all the runs that start here"
    elif reason is not None and back_to is not None:
        # A lasso breaks the rule by repeating forever, so the note names the loop, and no
        # single state in it is marked as the one that breaks.
        if back_to == last_idx:
            reason = f"repeats here forever, so it {reason}"
        else:
            reason = f"goes back to {header_of(back_to)} and repeats forever, so it {reason}"

    for idx, step in enumerate(steps):
        state, action, args, _ = _extract_step(step, f"trace step {idx}")
        nodes.append(
            TraceNode(
                node_id=f"S{idx}",
                header=header_of(idx),
                state=state,
                note=reason if idx == last_idx else None,
                breaks=reason is not None and back_to is None and idx == last_idx,
                repeats=back_to is not None and idx >= back_to,
            )
        )
        if idx > 0:
            edges.append(
                TraceEdge(
                    src=f"S{idx - 1}",
                    dst=f"S{idx}",
                    label=format_action(action, args, default="step"),
                )
            )

    if back_to is not None:
        back_step = data.get("back_step")
        if isinstance(back_step, dict):
            loop_label = format_action(
                back_step.get("action"),
                back_step.get("args"),
                default="stutter (loops forever)",
            )
        else:
            loop_label = "stutter (loops forever)"
        edges.append(TraceEdge(src=f"S{last_idx}", dst=f"S{back_to}", label=loop_label))

    return TraceDiagram(
        nodes=nodes,
        edges=edges,
        starts_from_init=True,
        comments=[],
        input_kind="complete_model",
        # The search stops at the first state that breaks an invariant or a step property, or
        # has no step. A temporal property is checked after the search is complete, and the
        # report lists in `unchecked` those it then didn't get to.
        stopped_early=kind in {"invariant", "step_property", "deadlock"},
    )


def _from_witness(witness: dict[str, Any]) -> TraceDiagram:
    """A shortest example path that a passing `possibly` or `possibly_fair` reports."""
    steps = witness.get("trace")
    if not isinstance(steps, list) or not steps:
        raise TraceError("witness has no trace steps to render")
    kind = witness.get("kind")
    what = _WITNESS_KINDS.get(str(kind), "an example path")
    name = _strip_action_prefix(str(witness.get("name", "the property")))
    nodes: list[TraceNode] = []
    edges: list[TraceEdge] = []
    last_idx = len(steps) - 1
    for idx, step in enumerate(steps):
        state, action, args, _ = _extract_step(step, f"witness step {idx}")
        nodes.append(
            TraceNode(
                node_id=f"S{idx}",
                header="Init" if idx == 0 else f"Step {idx}",
                state=state,
                note=f"{name}: {what}" if idx == last_idx else None,
            )
        )
        if idx > 0:
            edges.append(
                TraceEdge(
                    src=f"S{idx - 1}",
                    dst=f"S{idx}",
                    label=format_action(action, args, default="step"),
                )
            )
    return TraceDiagram(
        nodes=nodes,
        edges=edges,
        starts_from_init=True,
        # spock checks every initial state, and shows one shortest path as an example.
        comments=[f"witness for {name}: one example, not every path"],
        input_kind="complete_model",
    )


def _from_prove(data: dict[str, Any], failure_index: int) -> TraceDiagram:
    outcome = _as_outcome(data)
    kind = outcome.get("kind")
    failures = data.get("failures")
    if not isinstance(failures, list) or not failures:
        raise TraceError(f"no proof failures to render (outcome: {kind or 'unknown'})")
    if failure_index < 0 or failure_index >= len(failures):
        raise TraceError(f"--failure-index {failure_index} out of range (0..{len(failures) - 1})")

    failure = failures[failure_index]
    if not isinstance(failure, dict):
        raise TraceError(f"proof failure {failure_index} must be a JSON object")
    f_kind = str(failure.get("kind") or "failure")
    target = str(failure.get("label") or failure.get("target") or f_kind)
    reason = f"breaks {f_kind}: {_strip_action_prefix(target)}"
    pre_step = _optional_step(failure.get("pre"))
    post_step = _optional_step(failure.get("post"))
    reach = failure.get("reachability")

    nodes: list[TraceNode] = []
    edges: list[TraceEdge] = []

    raw_witness = reach.get("witness") if isinstance(reach, dict) else None
    if isinstance(reach, dict) and reach.get("kind") == "reachable" and raw_witness is not None:
        if not isinstance(raw_witness, list):
            raise TraceError("proof reachability 'witness' must be a JSON array")
        if raw_witness:
            witness = raw_witness
            for idx, step in enumerate(witness):
                state, action, args, _ = _extract_step(step, f"witness step {idx}")
                is_last = (idx == len(witness) - 1) and (post_step is None)
                nodes.append(
                    TraceNode(
                        node_id=f"S{idx}",
                        header="Init" if idx == 0 else f"Step {idx}",
                        state=state,
                        note=reason if is_last else None,
                        breaks=is_last,
                    )
                )
                if idx > 0:
                    edges.append(
                        TraceEdge(
                            src=f"S{idx - 1}",
                            dst=f"S{idx}",
                            label=format_action(action, args, default="step"),
                        )
                    )
            if post_step is not None:
                post_state, post_act, post_args = post_step
                post_idx = len(witness)
                nodes.append(
                    TraceNode(
                        node_id=f"S{post_idx}",
                        header=f"Step {post_idx}",
                        state=post_state,
                        note=reason,
                        breaks=True,
                    )
                )
                edges.append(
                    TraceEdge(
                        src=f"S{post_idx - 1}",
                        dst=f"S{post_idx}",
                        label=format_action(
                            post_act or failure.get("action"), post_args, default="step"
                        ),
                    )
                )
            return TraceDiagram(
                nodes=nodes,
                edges=edges,
                starts_from_init=True,
                comments=[],
                input_kind="complete_model",
            )

    raw_depth = (
        reach.get("depth")
        if isinstance(reach, dict) and reach.get("kind") == "unreachable"
        else None
    )
    unreached_depth = raw_depth if _is_strict_int(raw_depth) else None
    pre_header = (
        f"CTI pre-state (unreached within depth {unreached_depth})"
        if unreached_depth is not None
        else "CTI pre-state"
    )

    if pre_step is not None:
        pre_state, _, _ = pre_step
        nodes.append(
            TraceNode(
                node_id="S0",
                header=pre_header,
                state=pre_state,
                note=None if post_step is not None else reason,
                breaks=post_step is None,
            )
        )
        if post_step is not None:
            post_state, post_act, post_args = post_step
            nodes.append(
                TraceNode(
                    node_id="S1",
                    header="CTI post-state",
                    state=post_state,
                    note=reason,
                    breaks=True,
                )
            )
            edges.append(
                TraceEdge(
                    src="S0",
                    dst="S1",
                    label=format_action(
                        post_act or failure.get("action"), post_args, default="step"
                    ),
                )
            )
    elif post_step is not None:
        post_state, _, _ = post_step
        nodes.append(
            TraceNode(
                node_id="S0",
                header="CTI state",
                state=post_state,
                note=reason,
                breaks=True,
            )
        )
    else:
        raise TraceError(f"proof failure {failure_index} contains neither pre nor post state")

    return TraceDiagram(
        nodes=nodes,
        edges=edges,
        starts_from_init=False,
        comments=[],
        input_kind="complete_model",
    )


def _from_trace(data: dict[str, Any]) -> TraceDiagram:
    behavior = data.get("behavior")
    outcome = _as_outcome(data)
    kind = outcome.get("kind")
    if not isinstance(behavior, list):
        raise TraceError("trace JSON is missing a 'behavior' array")

    comments: list[str] = []
    if kind == "coverage":
        errors = outcome.get("errors") or []
        if not isinstance(errors, list):
            raise TraceError("coverage outcome 'errors' must be a JSON array")
        if errors:
            comments.append(f"coverage gate failed: {'; '.join(str(e) for e in errors)}")

    if not behavior and kind != "diverges":
        raise TraceError(f"no behavior steps to render (outcome: {kind or 'unknown'})")

    is_step_break = kind in {"invariant", "step_property", "error"}
    last_idx = len(behavior) - 1
    nodes: list[TraceNode] = []
    edges: list[TraceEdge] = []

    for idx, step in enumerate(behavior):
        state, action, args, line = _extract_step(step, f"behavior step {idx}")
        if line is not None and not _is_strict_int(line):
            raise TraceError(f"behavior step {idx} has non-integer 'line': {line!r}")
        if _is_strict_int(line):
            header = f"Step {idx} (L{line})"
        elif line is None and idx > 0:
            header = f"Step {idx} (hidden)"
        else:
            header = f"Step {idx}"

        break_here = is_step_break and idx == last_idx
        nodes.append(
            TraceNode(
                node_id=f"S{idx}",
                header=header,
                state=state,
                note=_format_violation_reason(outcome) if break_here else None,
                breaks=break_here,
            )
        )
        if idx > 0:
            edges.append(
                TraceEdge(
                    src=f"S{idx - 1}",
                    dst=f"S{idx}",
                    label=format_action(action, args, default="stutter"),
                )
            )

    if kind == "diverges":
        div_line = outcome.get("line")
        div_header = f"Line {div_line} diverges" if _is_strict_int(div_line) else "Trace diverges"
        raw_misses = outcome.get("misses")
        if raw_misses is not None and not isinstance(raw_misses, list):
            raise TraceError("trace outcome 'misses' must be a JSON array")
        edge_label, note_text = _format_miss(raw_misses or [])
        nodes.append(
            TraceNode(
                node_id="Diverge",
                header=div_header,
                state=None,
                note=note_text,
                breaks=True,
            )
        )
        src = f"S{last_idx}" if behavior else "[*]"
        edges.append(TraceEdge(src=src, dst="Diverge", label=edge_label))

    return TraceDiagram(
        nodes=nodes,
        edges=edges,
        starts_from_init=bool(behavior),
        comments=comments,
        input_kind="reconstructed_behavior",
        stopped_early=kind in {"invariant", "step_property"},
    )


def _not_a_run(obj: dict[str, Any]) -> str | None:
    """What a spock 0.18 JSON report that holds no run is, and where to get one; else None."""
    if isinstance(obj.get("lints"), list):
        return "a `spock lint --json` report lists findings, not a run"
    if "code" in obj and "typecheck_errors" in obj:
        return (
            "a `spock migrate --json` report holds the translated spec, not a run; "
            "check the spec with `spock check --json` and draw that report"
        )
    if isinstance(obj.get("traces"), list):
        return (
            "a `spock trace gen --json` summary holds its runs under `traces`; draw one as "
            "JSON lines: `spock trace gen SPEC --model M` prints one, `--out DIR` writes a file each"
        )
    if "mode" in obj and "entry" in obj:
        if "actual" in obj:
            return (
                "a `spock test --json` report has counts, not a run; a failing test's `replay` "
                "command reruns its seed and prints where the run left the model"
            )
        return "`spock test --list --json` lists `test` blocks, not a run"
    return None


def _extract_observation(obj: dict[str, Any], idx: int) -> tuple[dict[str, Any], str | None, Any]:
    # `spock trace` refuses a line with any other key, naming the first in sorted order.
    extra = sorted(set(obj) - _OBSERVATION_KEYS)
    if extra:
        raise TraceError(
            _not_a_run(obj)
            or f"observation step {idx}: a line of a run has `action`, `args` and `state`, "
            f"not `{extra[0]}`, and spock trace refuses it too"
        )

    raw_state = obj.get("state")
    if raw_state is None:
        state: dict[str, Any] = {}
    elif isinstance(raw_state, dict):
        state = dict(raw_state)
    else:
        raise TraceError(f"observation step {idx} 'state' must be a JSON object")

    raw_action = obj.get("action")
    if raw_action is not None and not isinstance(raw_action, str):
        raise TraceError(f"observation step {idx} 'action' must be a string")

    raw_args = obj.get("args")
    if raw_args is not None and not isinstance(raw_args, list):
        raise TraceError(f"observation step {idx} 'args' must be a JSON array")

    return state, raw_action, raw_args


def _from_ndjson_steps(items: list[dict[str, Any]]) -> TraceDiagram:
    if not items:
        raise TraceError("empty trace input")
    nodes: list[TraceNode] = []
    edges: list[TraceEdge] = []
    init_label: str | None = None

    for idx, obj in enumerate(items):
        state, action, args = _extract_observation(obj, idx)
        nodes.append(TraceNode(node_id=f"S{idx}", header=f"Step {idx}", state=state))
        if idx == 0:
            if action is not None:
                init_label = format_action(action, args, default="init")
        else:
            edges.append(
                TraceEdge(
                    src=f"S{idx - 1}",
                    dst=f"S{idx}",
                    label=format_action(action, args, default="step"),
                )
            )
    return TraceDiagram(
        nodes=nodes,
        edges=edges,
        starts_from_init=True,
        comments=["partial runtime observations (omitted fields are unobserved)"],
        input_kind="partial_observation",
        init_label=init_label,
    )


def _unchecked(data: dict[str, Any]) -> tuple[str, ...]:
    """The rules a spock report says the run did not check all of."""
    raw = data.get("unchecked")
    if raw is None:
        return ()
    if not isinstance(raw, list) or not all(isinstance(name, str) for name in raw):
        raise TraceError("report 'unchecked' must be a JSON array of strings")
    return tuple(_strip_action_prefix(name) for name in raw)


def _expectation(data: dict[str, Any]) -> list[str]:
    """A comment with the model's `expect` and whether the report meets it, if it says."""
    expected, matched = data.get("expected"), data.get("expectation_matched")
    if isinstance(expected, str) and isinstance(matched, bool):
        return [f"expect = {expected}: {'met' if matched else 'not met'}"]
    return []


def _is_report(data: dict[str, Any]) -> bool:
    has_report_version = _is_strict_int(data.get("version"))
    has_outcome_obj = isinstance(data.get("outcome"), dict)
    return (
        has_report_version and ("outcome" in data or isinstance(data.get("results"), list))
    ) or (
        has_outcome_obj and any(k in data for k in ("behavior", "obligations", "failures", "trace"))
    )


def _pick_report(reports: list[dict[str, Any]], model: str | None) -> dict[str, Any]:
    """The report for `model`, or the only report when `model` is None."""
    names = ", ".join(str(r.get("model")) for r in reports)
    if model is None:
        if len(reports) == 1:
            return reports[0]
        raise TraceError(
            f"the input has {len(reports)} reports, for models {names}; pick one with --model NAME"
        )
    found = [r for r in reports if r.get("model") == model]
    if not found:
        raise TraceError(f"no report for model {model!r}; the input has {names}")
    if len(found) > 1:
        specs = ", ".join(str(r.get("spec")) for r in found)
        raise TraceError(
            f"{len(found)} reports for model {model!r}, from {specs}; pass one spec's reports"
        )
    return found[0]


def _from_report(
    data: dict[str, Any], *, failure_index: int, witness: str | None = None
) -> TraceDiagram:
    unchecked = _unchecked(data)
    if witness is not None and "witnesses" not in data and "trace" not in data:
        raise TraceError("--witness picks one of a report's witnesses; this report has none")
    if "behavior" in data:
        diagram = _from_trace(data)
    elif "obligations" in data or "failures" in data:
        diagram = _from_prove(data, failure_index=failure_index)
    elif "trace" in data and isinstance(data["trace"], list):
        diagram = _from_check_or_symbolic(data, witness=witness)
    elif isinstance(data.get("results"), list):
        raise TraceError(
            "a spock 0.13 `spock test --json` summary has no traces; "
            "pass spock check/prove/trace --json output instead"
        )
    else:
        raise TraceError("unrecognized spock JSON report format")
    return dataclasses.replace(
        diagram, unchecked=unchecked, comments=[*_expectation(data), *diagram.comments]
    )


def _is_stream_event(data: dict[str, Any]) -> bool:
    """A note, diagnostic or error line that spock writes on stderr under `--json`."""
    return data.get("kind") in _STREAM_EVENTS and "outcome" not in data and "state" not in data


def parse_input(
    raw_text: str,
    *,
    failure_index: int = 0,
    model: str | None = None,
    witness: str | None = None,
) -> TraceDiagram:
    """Parse spock JSON reports or raw NDJSON trace lines into a TraceDiagram.

    The input is one report, JSON lines of reports (as `spock check` and `spock prove` write
    them, one for each model), or a run's observations. `model` picks a report, and `witness`
    one of a passing report's witnesses. Lines spock writes on stderr under `--json` (notes,
    diagnostics and errors) are skipped, so stdout and stderr may come merged.
    """
    stripped = raw_text.strip()
    if not stripped:
        raise TraceError("empty input")

    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        items: list[dict[str, Any]] = []
        for lineno, line in enumerate(raw_text.splitlines(), start=1):
            text = line.strip()
            if not text:
                continue
            try:
                obj = json.loads(text)
            except json.JSONDecodeError as exc:
                if text.startswith(("generated ", "--- trace ")):
                    raise TraceError(
                        "`spock trace gen --count N` prints several runs between headers; "
                        "draw one: pass `--count 1`, or `--out DIR` for a file each"
                    ) from exc
                raise TraceError(f"invalid JSON on line {lineno}: {exc.msg}") from exc
            if not isinstance(obj, dict):
                raise TraceError(f"NDJSON line {lineno} must be a JSON object")
            if _is_stream_event(obj):
                continue
            items.append(obj)
        if not items:
            raise TraceError("the input has only spock notes, diagnostics or errors, no report")
        reports = [obj for obj in items if _is_report(obj)]
        if reports:
            if len(reports) != len(items):
                raise TraceError("the input mixes spock reports with other JSON lines")
            return _from_report(
                _pick_report(reports, model), failure_index=failure_index, witness=witness
            )
        parsed = items
    else:
        if isinstance(parsed, dict) and _is_stream_event(parsed):
            raise TraceError("the input has only spock notes, diagnostics or errors, no report")
        if isinstance(parsed, dict) and _is_report(parsed):
            return _from_report(
                _pick_report([parsed], model), failure_index=failure_index, witness=witness
            )
        if isinstance(parsed, dict):
            parsed = [parsed]
        elif not isinstance(parsed, list):
            raise TraceError("expected a JSON object or NDJSON lines")
        elif not all(isinstance(item, dict) for item in parsed):
            raise TraceError("JSON array input must contain objects")

    diagram = _from_ndjson_steps(parsed)
    if model is not None:
        raise TraceError("--model picks a spock report; the input is a run's observations")
    if witness is not None:
        raise TraceError("--witness picks a report's witness; the input is a run's observations")
    return diagram


def _pairs(value: Any) -> dict[str, list[Any]] | None:
    """The `[key, value]` pairs of a list, by printed key, or None if it isn't such a list.

    spock writes a map as a list of pairs, and a sequence of pairs the same way, so either can
    be here.
    """
    if not isinstance(value, list) or not value:
        return None
    pairs: dict[str, list[Any]] = {}
    for item in value:
        if not (
            isinstance(item, list) and len(item) == 2 and isinstance(item[0], (str, int, bool))
        ):
            return None
        key = format_value(item[0])
        if key in pairs:
            return None
        pairs[key] = item
    return pairs


def _changed(key: str, value: Any, before: Any) -> list[str]:
    """The lines for a field whose value changed.

    For two lists of pairs with unique keys, the lines name only the entries that changed, if
    replaying them on the value before gives the new value: a changed entry stays in its place,
    a removed one goes, and a new one goes at the end. Otherwise, as for a reordered sequence
    of pairs, the line is the whole value.
    """
    whole = [f"{key} = {format_value(value)}"]
    new, old = _pairs(value), _pairs(before)
    if new is None or old is None:
        return whole
    replayed = [new[k] for k in old if k in new] + [p for k, p in new.items() if k not in old]
    if not _json_equal(replayed, value):
        return whole
    lines = [
        f"{key}[{k}] = {format_value(p[1])}"
        for k, p in new.items()
        if k not in old or not _json_equal(p, old[k])
    ]
    lines.extend(f"{key}[{k}] = (removed)" for k in old if k not in new)
    return lines


def _changed_fields(
    state: dict[str, Any], prev_state: dict[str, Any], keys: Sequence[str]
) -> list[str]:
    changed: list[str] = []
    for k in keys:
        if k not in prev_state:
            changed.append(f"{k} = {format_value(state[k])}")
        elif not _json_equal(state[k], prev_state[k]):
            changed.extend(_changed(k, state[k], prev_state[k]))
    return changed


def _select_fields(
    state: dict[str, Any],
    prev_state: dict[str, Any] | None,
    *,
    fields_filter: Sequence[str] | None,
    diff_only: bool,
    input_kind: InputKind,
) -> list[str]:
    keys = [k for k in fields_filter if k in state] if fields_filter else list(state.keys())
    if input_kind == "partial_observation":
        if not keys:
            return ["(unobserved)"]
        if not diff_only or prev_state is None:
            return [f"{k} = {format_value(state[k])}" for k in keys]
        changed = _changed_fields(state, prev_state, keys)
        return changed or ["(unchanged)"]

    if not diff_only or prev_state is None:
        lines = [f"{k} = {format_value(state[k])}" for k in keys]
        return lines or ["(empty)"]

    changed = _changed_fields(state, prev_state, keys)
    if not fields_filter:
        for removed in prev_state:
            if removed not in state:
                changed.append(f"{removed} = (removed)")
    return changed or ["(unchanged)"]


def render_mermaid(
    diagram: TraceDiagram,
    *,
    diff_only: bool = False,
    fields: Sequence[str] | None = None,
    direction: str = "TB",
    title: str | None = None,
) -> str:
    """Render a TraceDiagram as Mermaid stateDiagram-v2 text."""
    lines: list[str] = ["stateDiagram-v2"]
    if title:
        lines.append(f"  %% {_sanitize_inline(title)}")
    for comment in diagram.comments:
        lines.append(f"  %% {_sanitize_inline(comment)}")
    lines.append(f"  direction {direction}")

    prev_state: dict[str, Any] | None = None
    break_nodes: list[str] = []
    repeat_nodes: list[str] = []
    notes: dict[str, list[str]] = {}

    for node in diagram.nodes:
        pieces = [_escape_state_piece(node.header)]
        if node.state is not None:
            field_lines = _select_fields(
                node.state,
                prev_state,
                fields_filter=fields,
                diff_only=diff_only,
                input_kind=diagram.input_kind,
            )
            pieces.extend(_escape_state_piece(entry) for entry in field_lines)
            if diagram.input_kind == "partial_observation":
                prev_state = (
                    dict(node.state) if prev_state is None else {**prev_state, **node.state}
                )
            else:
                prev_state = node.state
        label = "<br/>".join(pieces)
        lines.append(f'  state "{label}" as {node.node_id}')
        if node.note:
            notes.setdefault(node.node_id, []).append(node.note)
        if node.breaks:
            break_nodes.append(node.node_id)
        if node.repeats:
            repeat_nodes.append(node.node_id)

    if diagram.stopped_early and diagram.nodes:
        notes.setdefault(diagram.nodes[-1].node_id, []).append(_STOPS_HERE)
    if diagram.unchecked and diagram.nodes:
        names = ", ".join(diagram.unchecked)
        notes.setdefault(diagram.nodes[-1].node_id, []).append(
            f"this run did not check all of {names}"
        )

    if diagram.starts_from_init and diagram.nodes:
        suffix = f" : {_mermaid_label(diagram.init_label)}" if diagram.init_label else ""
        lines.append(f"  [*] --> {diagram.nodes[0].node_id}{suffix}")

    for edge in diagram.edges:
        suffix = f" : {_mermaid_label(edge.label)}" if edge.label else ""
        lines.append(f"  {edge.src} --> {edge.dst}{suffix}")

    for node_id, texts in notes.items():
        note_text = "<br/>".join(_mermaid_label(_sanitize_inline(text)) for text in texts)
        lines.append(f"  note right of {node_id} : {note_text}")

    if break_nodes:
        lines.append("  classDef breaks fill:#fee2e2,stroke:#dc2626,color:#7f1d1d")
        for node_id in break_nodes:
            lines.append(f"  class {node_id} breaks")
    if repeat_nodes:
        lines.append("  classDef repeats stroke:#9b35d6,stroke-width:2.5px,stroke-dasharray:6 3")
        for node_id in repeat_nodes:
            lines.append(f"  class {node_id} repeats")

    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Convert a single spock check/prove/trace --json report (or raw NDJSON lines) "
            "into a Mermaid stateDiagram-v2."
        )
    )
    parser.add_argument(
        "input",
        nargs="?",
        default="-",
        help="Path to spock --json output or .jsonl trace (default: stdin '-')",
    )
    parser.add_argument(
        "-o",
        "--out",
        type=Path,
        default=None,
        help="Write Mermaid output to this file instead of stdout",
    )
    parser.add_argument(
        "--diff-only",
        action="store_true",
        help="After the first state, show only fields that changed from the previous state",
    )
    parser.add_argument(
        "--fields",
        default=None,
        help="Comma-separated list of State fields to display in order",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Model whose report to render, when the input has several (JSON lines)",
    )
    parser.add_argument(
        "--witness",
        default=None,
        help=(
            "Witness to render from a passing possibly/possibly_fair report, by property name "
            "(default: the first, when the report has no trace)"
        ),
    )
    parser.add_argument(
        "--failure-index",
        type=int,
        default=0,
        help="Failure index to render from spock prove --json failures[] (default: 0)",
    )
    parser.add_argument(
        "--direction",
        choices=("TB", "LR"),
        default="TB",
        help="Mermaid layout direction (default: TB)",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Optional comment title emitted inside the diagram",
    )
    return parser


def _quiet_broken_pipe() -> None:
    """Redirect stdout fd to /dev/null on BrokenPipeError so interpreter exit stays quiet."""
    devnull: int | None = None
    try:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
    except (OSError, ValueError, AttributeError):
        pass
    finally:
        if devnull is not None:
            os.close(devnull)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    try:
        if args.input == "-":
            raw_text = sys.stdin.read()
        else:
            raw_text = Path(args.input).read_text(encoding="utf-8")
        diagram = parse_input(
            raw_text, failure_index=args.failure_index, model=args.model, witness=args.witness
        )
        fields = [f.strip() for f in args.fields.split(",") if f.strip()] if args.fields else None
        rendered = render_mermaid(
            diagram,
            diff_only=args.diff_only,
            fields=fields,
            direction=args.direction,
            title=args.title,
        )
        if args.out is not None:
            args.out.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
            sys.stdout.flush()
    except BrokenPipeError:
        _quiet_broken_pipe()
        return 0
    except (OSError, UnicodeDecodeError, TraceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
