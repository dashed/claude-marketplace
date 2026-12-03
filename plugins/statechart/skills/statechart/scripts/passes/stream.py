"""Two-pass streaming projection of TLC's graph.dot into quotient chart states."""

from __future__ import annotations

from array import array
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import js
from frontends.dot import EDGE, NODE, parse_state, unescape_dot
from frontends.marks import read_counterexample
from ir import (
    Answers,
    Bug,
    CheckedView,
    Graph,
    Lasso,
    Mark,
    Model,
    PathStep,
    ProjectedData,
    Property,
    RawCounts,
    Rule,
    Shape,
    State,
    StatechartError,
    Step,
    StoryStep,
    Trace,
    TraceState,
    Value,
    Vars,
    Verdict,
    WitnessResult,
    default_state,
    has_rule,
    has_section,
    must,
    past_state,
    rule_key,
    state_key,
    state_text,
    text_key,
    tuple_key,
    values_of,
)
from passes.label import shape_of, step_of, unlabeled_step, witness_story_of

_PARSE_CACHE_LIMIT = 8192
_VARS_LRU_LIMIT = 2048


@dataclass(eq=False)
class StreamOverflow:
    limit: int


@dataclass(eq=False)
class StreamProjected:
    graph: Graph
    bugs: list[Bug]
    properties: list[Property]
    projected: ProjectedData
    undrawn: list[str]


def _decode_dot_line(raw: bytes) -> str:
    text = raw.rstrip(b"\n").decode("utf-8", "replace")
    return text[:-1] if text.endswith("\r") else text


def _rules_key(rules: list[Rule]) -> str:
    if not rules:
        return "[]"
    return tuple_key(sorted((rule_key(r) for r in rules), key=text_key))


def stream_project_dot(
    dot_file: str,
    spec: Any,
    view: CheckedView,
    marks: Iterable[Mark],
    rules: list[Rule],
    verdicts: dict[str, Verdict],
    property_items: list[tuple[Property, Trace | None]],
    deadlock_rule: Rule | None,
    excludes: bool,
    max_chart_states: int,
    witness_result: WitnessResult | None,
    *,
    partial: bool = False,
) -> StreamProjected | StreamOverflow:
    """Stream `dot_file` in two passes without retaining raw states or edges in RAM."""
    by_name = {r.name: r for r in rules if r.kind == "invariant"}
    broken_by_key: dict[str, list[Rule]] = {}
    for m in marks:
        sk = state_key(m.values)
        bucket = broken_by_key.setdefault(sk, [])
        for name in m.broken:
            rule = by_name.get(name)
            if rule is not None and not has_rule(bucket, rule):
                bucket.append(rule)

    cex_by_rule: list[tuple[Rule, list[TraceState]]] = []
    wanted_keys: set[str] = set()
    for rule in rules:
        v = must(verdicts, rule_key(rule))
        if v.outcome != "broken" or not v.messages:
            continue
        cex = read_counterexample(v.messages)
        if not cex:
            raise StatechartError(f"TLC's trace for {rule.name} has no states.")
        cex_by_rule.append((rule, cex))
        for t in cex:
            wanted_keys.add(state_key(values_of(t.vars, spec.variables)))
    for _prop, trace in property_items:
        if trace is None:
            continue
        for s in trace.seq:
            if s.vars is not None:
                wanted_keys.add(state_key(values_of(s.vars, spec.variables)))

    step_fn = step_of(view)
    witness_story = witness_story_of(witness_result, view)

    dot_to_idx: dict[str, int] = {}
    raw_shape = array("I")
    raw_start = bytearray()
    raw_offset = array("Q")
    raw_breaks_id = array("I")
    raw_group_bucket = bytearray()

    shape_list: list[Shape] = []
    shape_map: dict[str, int] = {}
    shape_min_name: list[str] = []
    shape_groups: list[list[tuple[object, Any]]] = []
    region_names: list[str] = []
    regions_key: str | None = None
    region_sets: list[set[str]] = []

    breaks_map: dict[str, int] = {"[]": 0}
    breaks_lists: list[list[Rule]] = [[]]

    def register_breaks(b_rules: list[Rule]) -> int:
        if not b_rules:
            return 0
        bk = _rules_key(b_rules)
        bid = breaks_map.get(bk)
        if bid is None:
            bid = breaks_map[bk] = len(breaks_lists)
            breaks_lists.append(list(b_rules))
        return bid

    def intern_shape(vars_: Vars) -> tuple[int, str] | StreamOverflow:
        nonlocal region_names, regions_key, region_sets
        raw_name = default_state(vars_)
        shape = shape_of(view.state(vars_) if view.state else raw_name, vars_)
        if regions_key is None:
            region_names = list(shape)
            regions_key = tuple_key(region_names)
            region_sets = [set() for _ in region_names]
        elif tuple_key(list(shape)) != regions_key:
            raise StatechartError(
                f"The view's state() returned the regions {', '.join(region_names)} for one state and "
                f"{', '.join(shape)} for the state {state_text(vars_)}. Return the same "
                "regions for every state."
            )
        combo_parts = [tuple_key(shape[r]) for r in region_names]
        for r_idx, rk in enumerate(combo_parts):
            region_sets[r_idx].add(rk)
        if sum(len(s) for s in region_sets) > max_chart_states:
            return StreamOverflow(max_chart_states)
        sk_shape = tuple_key(combo_parts)
        sid = shape_map.get(sk_shape)
        if sid is None:
            sid = shape_map[sk_shape] = len(shape_list)
            shape_list.append(shape)
            shape_min_name.append(raw_name)
            shape_groups.append([])
        elif text_key(raw_name) < text_key(shape_min_name[sid]):
            shape_min_name[sid] = raw_name
        return sid, raw_name

    wanted_raw: dict[str, int] = {}
    drawn_keys: set[str] = set()
    need_state_key = bool(broken_by_key or wanted_keys)
    n_nodes = 0
    parsed_cache: dict[str, tuple[str, Value]] = {}
    with open(dot_file, "rb") as f:
        while True:
            offset = f.tell()
            raw_line = f.readline()
            if not raw_line:
                break
            line = _decode_dot_line(raw_line)
            node = NODE.match(line)
            if not node:
                continue
            if len(parsed_cache) > _PARSE_CACHE_LIMIT:
                parsed_cache.clear()
            vars_ = parse_state(unescape_dot(node.group(2)), parsed_cache)
            interned = intern_shape(vars_)
            if isinstance(interned, StreamOverflow):
                return interned
            sid, _ = interned
            idx = n_nodes
            n_nodes += 1
            dot_to_idx[node.group(1)] = idx
            raw_shape.append(sid)
            raw_start.append(1 if node.group(3) else 0)
            if view.step is not None or property_items:
                raw_offset.append(offset)
            if view.group is not None:
                g = view.group(vars_)
                gk = js.same_value(g)
                buckets = shape_groups[sid]
                gb = -1
                for b_idx, (existing_k, _) in enumerate(buckets):
                    if existing_k == gk:
                        gb = b_idx
                        break
                if gb == -1:
                    if len(buckets) < 2:
                        buckets.append((gk, g))
                        gb = len(buckets) - 1
                    else:
                        gb = 0
                raw_group_bucket.append(gb)
            else:
                raw_group_bucket.append(0)
            b_rules: list[Rule] = []
            if need_state_key:
                sk = state_key(values_of(vars_, spec.variables))
                b_rules = broken_by_key.get(sk, [])
                if b_rules:
                    drawn_keys.add(sk)
                if sk in wanted_keys and sk not in wanted_raw:
                    wanted_raw[sk] = idx
            raw_breaks_id.append(register_breaks(b_rules))

    if deadlock_rule is not None and not has_section(spec, "CONSTRAINT", "ACTION_CONSTRAINT"):
        has_out = bytearray(n_nodes)
        with open(dot_file, "rb") as f:
            for raw_line in f:
                edge = EDGE.match(_decode_dot_line(raw_line))
                if not edge:
                    continue
                u = dot_to_idx.get(edge.group(1))
                v = dot_to_idx.get(edge.group(2))
                if u is None or v is None:
                    raise StatechartError(
                        f"The TLC graph dump has a step {edge.group(3)} to or from a state that it does not list."
                    )
                has_out[u] = 1
        for idx in range(n_nodes):
            if not has_out[idx]:
                old_rules = breaks_lists[raw_breaks_id[idx]]
                if not has_rule(old_rules, deadlock_rule):
                    raw_breaks_id[idx] = register_breaks([*old_rules, deadlock_rule])

    loop_raw_indices: set[int] = set()
    for _prop, trace in property_items:
        if trace is None or trace.loop is None:
            continue
        for s in trace.seq[trace.loop :]:
            if s.vars is None:
                continue
            r_idx = wanted_raw.get(state_key(values_of(s.vars, spec.variables)))
            if r_idx is not None:
                loop_raw_indices.add(r_idx)

    q_map: dict[tuple[int, int, int, int], int] = {}
    q_nodes: list[tuple[int, int, int]] = []
    q_starts = bytearray()
    node_to_q = array("I")
    for idx in range(n_nodes):
        loop_tag = idx + 1 if idx in loop_raw_indices else 0
        key_q = (raw_shape[idx], raw_breaks_id[idx], raw_group_bucket[idx], loop_tag)
        qid = q_map.get(key_q)
        if qid is None:
            qid = q_map[key_q] = len(q_nodes)
            q_nodes.append((raw_shape[idx], raw_breaks_id[idx], raw_group_bucket[idx]))
            q_starts.append(raw_start[idx])
        elif raw_start[idx]:
            q_starts[qid] = 1
        node_to_q.append(qid)

    # Identify raw steps on single-region bug paths so self-loop steps aren't collapsed into `inside`.
    bug_self_loops: set[tuple[int, int, str]] = set()
    wanted_idx_set = set(wanted_raw.values())
    if len(region_names) == 1:
        for _rule, cex in cex_by_rule:
            for i in range(1, len(cex)):
                u_sk = state_key(values_of(cex[i - 1].vars, spec.variables))
                v_sk = state_key(values_of(cex[i].vars, spec.variables))
                u = wanted_raw.get(u_sk)
                v = wanted_raw.get(v_sk)
                if u is not None and v is not None and raw_shape[u] == raw_shape[v]:
                    bug_self_loops.add((u, v, cex[i].action))
        for _prop, trace in property_items:
            if trace is None:
                continue
            for i in range(1, len(trace.seq)):
                prev_v = trace.seq[i - 1].vars
                curr_v = trace.seq[i].vars
                if prev_v is None or curr_v is None:
                    continue
                u = wanted_raw.get(state_key(values_of(prev_v, spec.variables)))
                v = wanted_raw.get(state_key(values_of(curr_v, spec.variables)))
                if u is not None and v is not None and raw_shape[u] == raw_shape[v]:
                    bug_self_loops.add((u, v, trace.seq[i].action))

    vars_cache: OrderedDict[int, Vars] = OrderedDict()
    parse_lru_cache: dict[str, tuple[str, Value]] = {}

    with open(dot_file, "rb") as node_f, open(dot_file, "rb") as edge_f:

        def get_vars(idx: int) -> Vars:
            cached = vars_cache.get(idx)
            if cached is not None:
                vars_cache.move_to_end(idx)
                return cached
            node_f.seek(raw_offset[idx])
            line = _decode_dot_line(node_f.readline())
            node = NODE.match(line)
            if node is None:
                raise StatechartError(f"Failed to re-read node {idx} from {dot_file}.")
            if len(parse_lru_cache) > _PARSE_CACHE_LIMIT:
                parse_lru_cache.clear()
            parsed = parse_state(unescape_dot(node.group(2)), parse_lru_cache)
            if len(vars_cache) >= _VARS_LRU_LIMIT:
                vars_cache.popitem(last=False)
            vars_cache[idx] = parsed
            return parsed

        action_map: dict[str, int] = {}
        action_names: list[str] = []

        def intern_action(name: str) -> int:
            aid = action_map.get(name)
            if aid is None:
                aid = action_map[name] = len(action_names)
                action_names.append(name)
            return aid

        seen_edges: dict[int, int | set[int]] = {}
        trace_taken: set[tuple[int, int, str]] = set()
        q_edge_index: dict[tuple[int, int, str, str], int] = {}
        q_steps: list[Step] = []
        q_step_labels: list[str | None] = []
        hidden_candidates: dict[tuple[int, int, str], tuple[int, int]] = {}

        raw_steps = 0
        raw_quiet = 0
        raw_inside = 0

        for raw_line in edge_f:
            edge = EDGE.match(_decode_dot_line(raw_line))
            if not edge:
                continue
            u = dot_to_idx.get(edge.group(1))
            v = dot_to_idx.get(edge.group(2))
            action = edge.group(3)
            if u is None or v is None:
                raise StatechartError(
                    f"The TLC graph dump has a step {action} to or from a state that it does not list."
                )
            aid = intern_action(action)
            pair_key = u * n_nodes + v
            existing = seen_edges.get(pair_key)
            if existing is None:
                seen_edges[pair_key] = aid
            elif isinstance(existing, int):
                if existing == aid:
                    continue
                seen_edges[pair_key] = {existing, aid}
            else:
                if aid in existing:
                    continue
                existing.add(aid)

            raw_steps += 1
            if u in wanted_idx_set:
                trace_taken.add((u, v, action))

            lbl = action if view.step is None else step_fn(action, get_vars(u), get_vars(v))
            if lbl is None:
                raw_quiet += 1
                if property_items:
                    hk = (node_to_q[u], node_to_q[v], action)
                    if hk not in hidden_candidates:
                        hidden_candidates[hk] = (u, v)
                continue

            if raw_shape[u] == raw_shape[v]:
                if not (len(region_names) == 1 and (u, v, action) in bug_self_loops):
                    raw_inside += 1
                    if node_to_q[u] == node_to_q[v]:
                        continue

            q_u = node_to_q[u]
            q_v = node_to_q[v]
            ek = (q_u, q_v, action, lbl)
            if ek not in q_edge_index:
                q_edge_index[ek] = len(q_steps)
                q_steps.append(Step(str(q_u), str(q_v), action))
                q_step_labels.append(lbl)

        # Build quotient Graph
        states: dict[str, State] = {}
        q_shapes: list[Shape] = []
        q_groups: list[Any] = []
        for qid, (sid, bid, gb) in enumerate(q_nodes):
            states[str(qid)] = State(
                {"_": Model(shape_min_name[sid])},
                bool(q_starts[qid]),
                list(breaks_lists[bid]),
            )
            q_shapes.append(shape_list[sid])
            buckets = shape_groups[sid]
            q_groups.append(buckets[gb][1] if gb < len(buckets) else None)

        past_count = 0
        excluded_count = 0
        past_ids_by_key: dict[str, str] = {}
        past_shapes: list[Shape] = []
        past_groups: list[Any] = []

        def ensure_q_step(q_from: str, q_to: str, action: str, lbl: str) -> Step:
            ek = (int(q_from), int(q_to), action, lbl)
            j = q_edge_index.get(ek)
            if j is None:
                j = q_edge_index[ek] = len(q_steps)
                q_steps.append(Step(q_from, q_to, action))
                q_step_labels.append(lbl)
            return q_steps[j]

        def add_past_node(
            vars_: Vars, start: bool, marked: list[Rule], excluded_flag: bool, past_k: str
        ) -> str:
            nonlocal past_count, excluded_count
            existing_id = past_ids_by_key.get(past_k)
            if existing_id is not None:
                return existing_id
            qid = str(len(q_nodes) + len(past_shapes))
            past_ids_by_key[past_k] = qid
            sh = shape_of(view.state(vars_) if view.state else default_state(vars_), vars_)
            g = view.group(vars_) if view.group is not None else None
            states[qid] = past_state(
                {"_": Model(default_state(vars_))}, start, marked, excluded_flag
            )
            past_shapes.append(sh)
            past_groups.append(g)
            if excluded_flag:
                excluded_count += 1
            else:
                past_count += 1
            return qid

        bugs: list[Bug] = []
        stories: dict[Bug, list[StoryStep]] = {}

        for rule, cex in cex_by_rule:
            trace_raw: list[int | None] = []
            trace_keys: list[str] = []
            for t in cex:
                sk = state_key(values_of(t.vars, spec.variables))
                trace_keys.append(sk)
                trace_raw.append(wanted_raw.get(sk))
            end = len(cex) - 1
            if partial:
                if any(r is None for r in trace_raw):
                    continue
                step_ok = True
                for i in range(1, len(cex)):
                    prev_r = trace_raw[i - 1]
                    curr_r = trace_raw[i]
                    if (
                        prev_r is None
                        or curr_r is None
                        or (prev_r, curr_r, cex[i].action) not in trace_taken
                    ):
                        step_ok = False
                        break
                if not step_ok:
                    continue
            else:
                for i in range(end):
                    if trace_raw[i] is None:
                        raise StatechartError(
                            f"TLC's trace for {rule.name} has a state before its last that the dump does not list."
                        )

            end_raw = trace_raw[end]
            from_raw = trace_raw[end - 1] if end >= 1 else None
            end_action = cex[end].action
            taken = (
                from_raw is not None
                and end_raw is not None
                and (from_raw, end_raw, end_action) in trace_taken
            )
            is_excluded = excludes and end_raw is not None and end > 0 and not taken

            q_seq: list[str] = [str(node_to_q[r]) for r in trace_raw[:-1] if r is not None]
            if end_raw is not None and not is_excluded:
                last_qid = str(node_to_q[end_raw])
            elif is_excluded and end_raw is not None:
                past_k = f"past {end_raw} {end_action} {from_raw if from_raw is not None else 'undefined'}"
                end_breaks = list(breaks_lists[raw_breaks_id[end_raw]])
                last_qid = add_past_node(cex[end].vars, end == 0, end_breaks, True, past_k)
            else:
                end_sk = trace_keys[end]
                marked = broken_by_key.get(end_sk, [])
                drawn_keys.add(end_sk)
                last_qid = add_past_node(cex[end].vars, end == 0, marked, False, f"key:{end_sk}")
            q_seq.append(last_qid)

            end_state = must(states, last_qid)
            if not has_rule(end_state.breaks, rule):
                end_state.breaks.append(rule)
            if end_state.past:
                if end_state.ends is None:
                    end_state.ends = []
                end_state.ends.append(rule)

            path_steps: list[PathStep] = []
            story: list[StoryStep] = [
                StoryStep(
                    shape_of(
                        view.state(cex[0].vars) if view.state else default_state(cex[0].vars),
                        cex[0].vars,
                    )
                )
            ]
            bug_stub = Bug(rule, q_seq[0], path_steps)
            for i in range(1, len(cex)):
                lbl = (
                    cex[i].action
                    if view.step is None
                    else step_fn(cex[i].action, cex[i - 1].vars, cex[i].vars)
                )
                if lbl is None:
                    unlabeled_step(cex[i].action, cex[i - 1].vars, cex[i].vars, bug_stub)
                step_obj = ensure_q_step(q_seq[i - 1], q_seq[i], cex[i].action, lbl)
                path_steps.append(PathStep(cex[i].action, q_seq[i], step_obj))
                sh_i = shape_of(
                    view.state(cex[i].vars) if view.state else default_state(cex[i].vars),
                    cex[i].vars,
                )
                story.append(StoryStep(sh_i, lbl))
            bugs.append(bug_stub)
            stories[bug_stub] = story

        bugs.sort(key=lambda b: len(b.path))

        properties: list[Property] = []
        for prop, trace in property_items:
            if trace is None or not trace.seq:
                properties.append(
                    Property(prop.rule, prop.outcome, prop.messages, None, prop.initial_only)
                )
                continue
            seq_vars = trace.seq
            prop_q: list[str] = []
            ok = True
            prev_raw_idx = -1
            for i, s in enumerate(seq_vars):
                if s.vars is None:
                    ok = False
                    break
                r_idx = wanted_raw.get(state_key(values_of(s.vars, spec.variables)))
                if r_idx is None:
                    ok = False
                    break
                if i > 0 and (prev_raw_idx, r_idx, s.action) not in trace_taken:
                    ok = False
                    break
                prev_raw_idx = r_idx
                prop_q.append(str(node_to_q[r_idx]))
            if not ok or not prop_q:
                properties.append(
                    Property(prop.rule, prop.outcome, prop.messages, None, prop.initial_only)
                )
                continue
            prop_steps: list[PathStep] = []
            first_v = seq_vars[0].vars
            assert first_v is not None
            prop_story: list[StoryStep] = [
                StoryStep(
                    shape_of(view.state(first_v) if view.state else default_state(first_v), first_v)
                )
            ]
            stutters = trace.loop == len(seq_vars) - 1
            prop_bug = Bug(prop.rule, prop_q[0], prop_steps, loop=trace.loop, stutters=stutters)
            for i in range(1, len(seq_vars)):
                pv = seq_vars[i - 1].vars
                cv = seq_vars[i].vars
                assert pv is not None and cv is not None
                lbl = (
                    seq_vars[i].action if view.step is None else step_fn(seq_vars[i].action, pv, cv)
                )
                if lbl is None:
                    unlabeled_step(seq_vars[i].action, pv, cv, prop_bug)
                step_obj = ensure_q_step(prop_q[i - 1], prop_q[i], seq_vars[i].action, lbl)
                prop_steps.append(PathStep(seq_vars[i].action, prop_q[i], step_obj))
                prop_story.append(
                    StoryStep(
                        shape_of(view.state(cv) if view.state else default_state(cv), cv), lbl
                    )
                )
            if trace.loop is not None:
                in_loop_q = {int(prop_q[k]) for k in range(trace.loop, len(prop_q))}
                for (qu, qv, act), (ru, rv) in hidden_candidates.items():
                    if qu in in_loop_q and qv not in in_loop_q:
                        unlabeled_step(act, get_vars(ru), get_vars(rv), prop_bug)
            lasso_obj = Lasso(prop_q[0], prop_steps, trace.loop, stutters)
            properties.append(
                Property(prop.rule, prop.outcome, prop.messages, lasso_obj, prop.initial_only)
            )
            bugs.append(prop_bug)
            stories[prop_bug] = prop_story

    all_shapes = [*q_shapes, *past_shapes]
    all_groups = [*q_groups, *past_groups]
    answers = Answers(
        names=region_names or [""],
        shapes=all_shapes,
        labels=q_step_labels,
        group=lambda i: all_groups[i],
    )
    hidden = {r.name for k, rs in broken_by_key.items() if k not in drawn_keys for r in rs}
    return StreamProjected(
        graph=Graph(states, q_steps),
        bugs=bugs,
        properties=properties,
        undrawn=[r.name for r in rules if r.name in hidden],
        projected=ProjectedData(
            raw=RawCounts(n_nodes, raw_steps, past_count, excluded_count),
            inside=raw_inside,
            quiet=raw_quiet,
            stories=stories,
            answers=answers,
            bugs=bugs,
            witness_story=witness_story,
        ),
    )
