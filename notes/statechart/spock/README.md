# Formal Verification of `statechart` in Spock

Spock specifications extracted directly from [plugins/statechart/skills/statechart/scripts/](../../../plugins/statechart/skills/statechart/scripts/statechart.py) covering process lifecycle safety/liveness, `Assume_*` sensitivity checking, CLI engine & fallback routing, and streaming 2-bucket group conflict detection.

All specs run cleanly via `spock test --no-cache notes/statechart/spock` (**`12/12` models passed, `0` failed**).

## Modules & Verified Properties

| Spec | Models | Verified Verdict | Source Extracted From |
|---|---|---|---|
| [`lifecycle.spock`](lifecycle.spock) | `audited_safety`, `audited_liveness`, `tlc_stops_even_if_both_killed`, `bug_read_after_rename_toctou` | `240` distinct (safety), `199` distinct (liveness), TOCTOU mutant caught (`exit 12`) | `statechart.py`, `worker.py`, `janitor.py` (parity with [`CommandRunAudited.tla`](../lifecycle/CommandRunAudited.tla)) |
| [`assumptions.spock`](assumptions.spock) | `current_code_core_invariants`, `bug_false_together_claim`, `fixed_unbounded_proof` | `1387` distinct (core), **SC-1 bug reproduced** (`7` states), **`336/336` unbounded EPR obligations proved** (`0.07 s`) | `run.py` (`eliminate`, `check_assumptions`), `backends/report.py` |
| [`engine_routing.spock`](engine_routing.spock) | `exhaustive_contract`, `bug_auto_jar_first` | `24577` distinct exhaustive contract check, priority-inversion mutant caught | `run.py` (`_find_runner`, chart fallback routing), `pipeline.py` |
| [`stream_groups.spock`](stream_groups.spock) | `finite_check`, `unbounded_proof`, `bug_single_bucket` | **`22/22` unbounded obligations proved**, 1-bucket mutant caught | `passes/stream.py` (`stream_project_dot` lines 214–231) |

## Key Finding: SC-1 (`assumptions.spock`)

In [`run.py`](../../../plugins/statechart/skills/statechart/scripts/run.py#L629-L637), `check_assumptions()` originally filtered rules eligible for the combined `all` relaxation run via:

```python
broken_single = {name for ac in out for name in ac.broken}
remaining = [r for r in held_rules if r.name not in broken_single]
```

And [`report.py`](../../../plugins/statechart/skills/statechart/scripts/backends/report.py#L282-L284) prints `"- <rule> holds only under a1 and a2 together."` whenever `combined.broken` is non-empty.

- **Counterexample (`bug_false_together_claim`, `7` states):** when `a1` preserves `r1` (`single_held`), `a2` hits the 100,000-state bound or stops (`r1` lands in `single_unchecked`), and the combined run breaks `r1`, `r1` is reported as holding *"only under a1 and a2 together"* even though `r1` was never checked under `a2` alone.
- **Unbounded fix (`fixed_unbounded_proof`):** requiring every rule in `remaining` to have actually held in every single-assumption run (`REQUIRE_ALL_SINGLE_HELD = true`) is proved across arbitrary unbounded `Rule` and `Assumption` sets (`336/336` obligations). *(Fixed in [`run.py`](../../../plugins/statechart/skills/statechart/scripts/run.py#L631-L632) by filtering `*ac.broken` and `*ac.not_checked` out of `remaining`, covered by `test_assume_combined_skips_rules_unchecked_in_single_run` in `tests/test_statechart.py`.)*

## Re-run Commands

```sh
spock test --no-cache notes/statechart/spock
spock prove --no-cache notes/statechart/spock/assumptions.spock --model fixed_unbounded_proof
spock check --no-cache notes/statechart/spock/assumptions.spock --model bug_false_together_claim
```
