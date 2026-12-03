# Handling Large Models & Writing Readable Views (`statechart`)

How to keep diagrams readable (~20 arrows) when state spaces grow past the 500-state chart budget, and when to switch tools.

## 1. Over-Budget Decision Playbook (> 500 Distinct States)

By default, `statechart` checks all rules in full (up to TLC limits), but skips dumping the full graph above `500` distinct states (`chart_budget`), falling back to `path_graph` (bug paths + optional `--witness` trace only). Choose among these options **without weakening rules**:

1. **Two-config pattern (recommended first)**:
   - Keep `Spec.cfg` for exhaustive safety verification (larger bounds, full concurrency).
   - Add a companion `SpecChart.cfg` (`--config SpecChart.cfg`) with smaller constants (e.g. `2` workers, `2` items, sound `SYMMETRY`) that stays under `500` states so humans get the full topology diagram while `Spec.cfg` verifies the real state space.
2. **Coarse `--view` + streaming projection (`--chart-budget N --max-chart-states M`)**:
   - When the raw graph is 600–50,000+ states only because of orthogonal sub-counters/IDs (timestamps, buffer contents, minor retries), collapse those sub-fields inside `view.py`'s `state(v)` and pass e.g. `--chart-budget 10000 --max-chart-states 40`.
   - `statechart` streams `graph.dot` in two passes (`passes/stream.py`) without retaining raw state dicts in RAM, merging equivalent `(shape, breaks, group)` nodes while preserving exact raw counts in `report.md`.
   - If the view itself still yields more than `--max-chart-states` diagram states (default `200` whenever `--chart-budget > 500`), `statechart` cleanly falls back to `path_graph`.
3. **Witness traces (`--witness PRED`)**:
   - On very large over-budget specs (even 0-bug runs), pass `--witness PRED` (where `PRED` is a zero-arity operator like `Goal` or `Completed`). `statechart` finds a shortest witness path and merges it with any broken-rule traces into `chart.mmd` + `## Witness: PRED` in `report.md`.
4. **Layered spec split**:
   - Separate orthogonal layers (e.g., admission/ownership vs wire retry mechanics) into two focused specs rather than one cartesian product.
5. **Escalate to `spock`** (see [`../SKILL.md`](../SKILL.md)):
   - If your property requires proving invariants across **arbitrary unbounded `N`**, large integer thresholds (with explicitly modeled checked-overflow, modular-wrapping, or saturating machine semantics — `--symbolic` uses mathematical `Int`, not automatic machine wraparound), or automated Rust `cargo test` conformance, use the `spock` skill (`spock prove` / `--symbolic` / `spock_trace`).

**Marks in a path-only chart.** A path-only chart does not draw every state, so its marks show only what the drawn states show. The same holds for a chart whose drawing run TLC stopped, and for a chart under a `CONSTRAINT` or `ACTION_CONSTRAINT` whose view has `state()` (the chart draws a state past the constraints only when it ends a rule's path):
- A state with no mark can still break a rule that breaks. The Legend has an entry with no class that says so, and `report.md` says so after the line about what the chart draws. Under the constraints, that entry names only the rules that break in a state past them that the chart does not draw (TLC reports each such state), and the report says that the chart draws a state past the constraints only at the end of a rule's path, with only that path's step into it.
- A chart state that the view's `state()` gives can stand for states that the chart does not draw, so it gets `mayBreak` ("in some cases") at most, never `breaks`. Only a view with no `state()` keeps `breaks`, because each chart state is then one model state.
- In a regions chart, a state gets a mark whenever the chart knows that a drawn state behind it breaks a rule, so it can have a mark even if no rule breaks in some of its combinations with the other regions: no state counts as clean. (In a full chart, a region state gets a mark only when each combination with it can break a rule.) `report.md` says so.
- When the reader needs complete marks, use the two-config pattern (option 1 above). Streaming projection (option 2 above) reads the whole `graph.dot`, so its marks are as complete as a full chart's unless TLC stopped the drawing run.

## 2. Writing High-Signal Python Views (`view.py`)

`statechart` imports `view.py` and accepts **only** `state`, `step`, `group`, `colors`, `title` (plus `__all__` or `_`-prefixed helpers). Every function must be **pure** (depends only on its arguments; `state` and `group` are cached per state/call).

### Choosing Diagram Layout (`state(v)`)
- **Flat chart** (`str`): `return "The worker holds the lease"` — best for small single-lifecycle flows.
- **Hierarchical parent/child boxes** (`list[str]`): `return ["The job is active", "Checking lease expiry"]` — use whenever an interruption (crash, `SIGTERM`, cancel, timeout) exits many states to the same destination. When every child of `"The job is active"` shares that transition, `statechart` lifts it to a single arrow from the parent! (Never use the same tuple both as a leaf state and as a parent.)
- **Parallel regions** (`dict[str, str | list[str]]`): `return {"Manager": ..., "Worker": ...}` — best for 2–3 orthogonal actors. Beware `regions_lie`: if a step changes multiple regions or depends on another region in an unrepresentable tuple pattern, `statechart` falls back to flat parent states and warns in `report.md`.

### Preserving Bug Marks & Clarity (~20 Arrows Target)
- **Never merge two states that break different rules** into the same `state(v)` label — otherwise a clean `breaks` becomes ambiguous `mayBreak` and the reader cannot tell which rule fails where. (In a path-only chart, every state that `state()` gives is `mayBreak` at most; see section 1.)
- **Hide repetitive noise via `step(action, from_, to)` returning `None`**, respecting four strict constraints:
  1. Every chart state remains reachable from a `[*]` start state.
  2. Every non-terminal chart state keeps at least one outgoing arrow.
  3. Hide **all** steps merging into a given arrow, or **none** (hiding only some alters the arrow's apparent guard condition).
  4. Document every hidden step class in your hand-off (verified against `report.md`'s `"The view hides N steps"` line).
- **Split an invisible self-loop** only when the reader needs to see a transition currently staying inside one state label.

### Full-Clause Labels ("Write the labels")
Readers view `chart.mmd` and `report.md` without opening code or TLA+:
- Use **4–12-word clauses** naming actor + object (`"The worker renews the lease"` instead of `"Renew"`).
- Write **no commas inside `step()` labels** so merged `"A or B"` arrows stay grammatical.
- Put **conditions in `[brackets]`** (`"you press play [while paused]"`) except cross-region conditions in a regions chart (which `statechart` generates automatically from sibling region names).
- Keep raw TLA+ identifiers, variable names, and semicolons (`#59;`) out of labels; write only facts true in *every* raw state behind that box.
- Set `group(v)` + `colors` (valid keys in `render.md`: `blue`, `orange`, `purple`, `yellow`, `teal`, `tan`, `pink`) to distinguish happy/active/error phases visually.
