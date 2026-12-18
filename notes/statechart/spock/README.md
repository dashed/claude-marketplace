# Formal Verification of `statechart` in Spock

Spock specifications extracted directly from [plugins/statechart/skills/statechart/scripts/](../../../plugins/statechart/skills/statechart/scripts/statechart.py) covering process lifecycle safety/liveness, `Assume_*` sensitivity checking, CLI engine & fallback routing, streaming 2-bucket group conflict detection, the `breaks`/`mayBreak` marks of chart states, and the words of the report's Chart key.

All specs run cleanly via `spock check --no-cache notes/statechart/spock` (**`36/36` models passed, `0` failed**, with spock 0.18.0 on 2026-12-17; the 31 before the Chart key models passed with 0.17.0 on 2026-12-12 and with 0.18.0 on 2026-12-14; the first 28 passed with spock `main` at `888a5fd` and with 0.16.0 (`fb6b99b`) on 2026-12-11, with the same counts). They write `exists` for "there is", so they need spock 0.14.0 or later; the 0.13.0 release rejects `exists`, and later releases reject the Boolean `any` the specs used before. The state counts below are exact, as TLC counts them: since 0.16.0 the default search skips fields and step orders that can't change a verdict, and reports fewer (`audited_safety` and `traced` 201, `exhaustive_contract` 9,601) unless you pass `--exact`.

## Modules & Verified Properties

| Spec | Models | Verified Verdict | Source Extracted From |
|---|---|---|---|
| [`lifecycle.spock`](lifecycle.spock) | `audited_safety`, `audited_liveness`, `tlc_stops_even_if_both_killed`, `bug_read_after_rename_toctou` | `240` distinct (safety), `199` distinct (liveness), TOCTOU mutant caught (`exit 12`) | `statechart.py`, `worker.py`, `janitor.py` (parity with [`CommandRunAudited.tla`](../lifecycle/CommandRunAudited.tla)) |
| [`traced.spock`](traced.spock) | `traced` | `240` distinct; the model that runs of the command are checked against with `spock trace` ([`../conformance/`](../conformance/README.md)): `audited_safety` with the steps no process logs made hidden | `tests/test_statechart.py` runs, logged by `conformance/tracer/` |
| [`assumptions.spock`](assumptions.spock) | `current_code_core_invariants`, `bug_false_together_claim`, `fixed_unbounded_proof` | `1387` distinct (core), **SC-1 bug reproduced** (`7` states), **`336/336` unbounded EPR obligations proved** (`0.07 s`) | `run.py` (`eliminate`, `check_assumptions`), `backends/report.py` |
| [`engine_routing.spock`](engine_routing.spock) | `exhaustive_contract`, `bug_auto_jar_first` | `24577` distinct exhaustive contract check, priority-inversion mutant caught | `run.py` (`_find_runner`, chart fallback routing), `pipeline.py` |
| [`stream_groups.spock`](stream_groups.spock) | `finite_check`, `unbounded_proof`, `bug_single_bucket` | **`22/22` unbounded obligations proved**, 1-bucket mutant caught | `passes/stream.py` (`stream_project_dot` lines 214–231) |
| [`marks.spock`](marks.spock) | `current_full`, `bug_paths_mode_claims_breaks`, `bug_partial_drawing_claims_breaks`, `bug_constraint_claims_breaks`, `bug_constraint_hides_break`, `bug_paths_mode_hides_break`, `bug_without_hidden_fixup`, `current_full_unbounded_proof`, `fixed_all_modes`, `fixed_all_modes_two_rules`, `wording_paths_mode_drawn_break_unmarked`, `witness_unseen_marks_state_with_clean_combination`, `witness_bounded_discloses_fewer_rules`, `witness_no_state_view_keeps_breaks`, `fixed_unbounded_proof`, `bug_key_red_line_names_partial_rule`, `bug_key_some_cases_without_a_fine_case`, `fixed_key_two_rules`, `fixed_key_regions`, `fixed_key_unbounded_proof` | `17568` distinct (current rule, full chart), **SC-2 false `breaks` reproduced** in paths mode, a stopped drawing and a full chart under a constraint (`11` states each), hidden breaks under a constraint (`17`) and in paths mode (`13`), fixed rule `137956` + `97512` distinct over all four modes, **`160/160` and `164/164` unbounded EPR obligations proved**; **SC-4 reproduced**: the old Chart key's red line names a rule that breaks in only some states (`14` states) and its orange line claims a fine case that isn't there (`12`), the key now holds on `97512` + `137956` distinct and is **proved `159/159`** | `passes/regions.py` (`clean`, `works`, `always`, the `hidden` fix-up), `backends/mermaid.py` (marks, `_breaks_in`), `passes/paths.py`, `passes/annotate.py` (`add_past`), `pipeline.py` (`Unseen`) |
| [`chart_key.spock`](chart_key.spock) | `first_group_color`, `first_bug_path`, `fixed_styles` | **SC-3 reproduced**: with the first chart key's classDefs, a group's fill is lost under `breaks` (`{Group, Breaks}`) and the bug path's border under `repeats` (`{BugPath, Repeats}`), `1` state each; the fixed classDefs show every named look on all `24` sets of marks | `backends/mermaid.py` (`_STYLES`, `_LOOKS`), `references/render.md` (CSS), code-walkthrough `template-shell.html` |

## Key Finding: SC-1 (`assumptions.spock`)

In [`run.py`](../../../plugins/statechart/skills/statechart/scripts/run.py#L629-L637), `check_assumptions()` originally filtered rules eligible for the combined `all` relaxation run via:

```python
broken_single = {name for ac in out for name in ac.broken}
remaining = [r for r in held_rules if r.name not in broken_single]
```

And [`report.py`](../../../plugins/statechart/skills/statechart/scripts/backends/report.py#L282-L284) prints `"- <rule> holds only under a1 and a2 together."` whenever `combined.broken` is non-empty.

- **Counterexample (`bug_false_together_claim`, `7` states):** when `a1` preserves `r1` (`single_held`), `a2` hits the 100,000-state bound or stops (`r1` lands in `single_unchecked`), and the combined run breaks `r1`, `r1` is reported as holding *"only under a1 and a2 together"* even though `r1` was never checked under `a2` alone.
- **Unbounded fix (`fixed_unbounded_proof`):** requiring every rule in `remaining` to have actually held in every single-assumption run (`REQUIRE_ALL_SINGLE_HELD = true`) is proved across arbitrary unbounded `Rule` and `Assumption` sets (`336/336` obligations). *(Fixed in [`run.py`](../../../plugins/statechart/skills/statechart/scripts/run.py#L631-L632) by filtering `*ac.broken` and `*ac.not_checked` out of `remaining`, covered by `test_assume_combined_skips_rules_unchecked_in_single_run` in `tests/test_statechart.py`.)*

## Key Finding: SC-2 (`marks.spock`)

A chart state stands for every model state that the view draws as it. `breaks` claims that every one of them breaks the rule, and `mayBreak` that some do. [`regions.py`](../../../plugins/statechart/skills/statechart/scripts/passes/regions.py) computed both over the chart state's `members`, the states that the drawn graph holds:

```python
always = all(has_rule(tla[i].breaks, rule) for i in s.members)
```

The model has four modes. **Full** charts hold every reachable state. **Bounded** charts are full charts under a CONSTRAINT or ACTION_CONSTRAINT: TLC also checks the states just past the constraints, but the chart draws one only at the end of a rule's path ([`annotate.py`](../../../plugins/statechart/skills/statechart/scripts/passes/annotate.py) `add_past`). **Partial** charts come from a drawing run that stopped early. **Paths** charts draw only the bug, lasso and witness paths, and record a rule only on the end of its path ([`paths.py`](../../../plugins/statechart/skills/statechart/scripts/passes/paths.py) `path_graph.bug`).

- **False `breaks` (`bug_paths_mode_claims_breaks`, `bug_partial_drawing_claims_breaks`, `bug_constraint_claims_breaks`, `11` states each):** two model states share a chart state, and only the one that breaks the rule is drawn. Every member breaks, so the chart claims `breaks`, though the undrawn state breaks nothing. Under a constraint, with `x` stepping by 1 or 2 and the bound `x <= 2`: `x = 3` past the bound is drawn at its path's end, and `x = 4`, also checked, is not.
- **Hidden breaks, with no caveat (`bug_constraint_hides_break`, `17` states; `bug_paths_mode_hides_break`, `13` states):** a chart state whose drawn states are clean is unmarked, though an undrawn state behind it breaks a rule. In paths mode, even a drawn state can break a rule that it doesn't record.
- **What holds in every mode, current and fixed:** `mayBreak` means that, for each rule the chart state names, some state behind it breaks that rule. Each break that the drawn graph records gets a marked chart state.
- **Full charts (`current_full`, `current_full_unbounded_proof`):** the current rule is right when the chart holds every state. `breaks` is true, no break is unmarked, and an unmarked chart state has a member whose combination holds no breaking state. `bug_without_hidden_fixup` shows that a regions chart needs the `hidden` fix-up for the second claim.
- **Fixed rule (`fixed_all_modes`, `fixed_all_modes_two_rules`, `fixed_unbounded_proof`):** [`pipeline.py`](../../../plugins/statechart/skills/statechart/scripts/pipeline.py) sets `Unseen` in paths mode, after a stopped drawing, and under a constraint when the view defines `state()`. Then no state is clean, so each chart state with a drawn break is marked. `always` is false unless the view has no `state()`, where each chart state is one model state (`witness_no_state_view_keeps_breaks` shows such a `breaks` is still drawn). The report says that a state with no mark can still break the rules that broke. Without `Unseen`, all the full-chart claims hold, including under a constraint with a view that has no `state()`. Proved for unbounded states, regions, chart states and rules.
- **Report sentences under `Unseen`:** every mark comes from a drawn state that is known to break a rule, and `Unseen.rules` names each rule that an unmarked chart state can hide (`unmarked_hides_only_disclosed_rules`). In paths mode and after a stopped drawing, `Unseen.rules` is every broken rule. Under a constraint, it is only the rules that a checked state the chart doesn't draw breaks ([`annotate.py`](../../../plugins/statechart/skills/statechart/scripts/passes/annotate.py) `undrawn()`, `stream.py`). That smaller list is still proved enough, and `witness_bounded_discloses_fewer_rules` shows it can leave out a broken rule. When the view defines `state()`, no chart state gets `breaks` (`capped_claims_no_breaks`). In a regions chart, a region state with a drawn break is marked even when one of its combinations breaks nothing (`witness_unseen_marks_state_with_clean_combination`). Under a constraint, the chart draws a state past it only when that state ends a rule's path (`holds_inside_and_path_ends`).
- **Report wording (`wording_paths_mode_drawn_break_unmarked`, `13` states):** a draft of `report.md` said "In each region, a state has a mark when a drawn state behind it breaks a rule". The model proves that under a constraint and after a stopped drawing (`drawn_breaking_state_is_marked`). In paths mode it is false: a drawn state on a witness path, or on another rule's path, can break a rule whose path ends elsewhere, so it records nothing, and its region states can stay unmarked. The final wording matches the model. In `SKILL.md`, a state gets a mark "whenever the chart knows that a drawn state behind it breaks a rule" (`unseen_marks_each_drawn_break`).
- **Negative controls:** mutants of the fix all fail. These drop the constraint clause, drop `not capped`, invert it, drop the one-state-per-chart-state fact, or keep clean states under `Unseen`.
- **Proof method:** `finish` computes `works` and `hidden` exactly as the code does for the bounded models. The unbounded proofs (`next_loose`) let them be any sets that satisfy the four facts in `loose()`, which the exact sets satisfy (`done_loose`). They also drop the bounded models' assumption that each broken rule's path end is drawn. Both changes cover more charts and keep each obligation in EPR. `unmarked_has_clean_combination` is outside EPR, so it is checked only in the bounded models.

## Key Finding: SC-3 (`chart_key.spock`)

`report.md` has a Chart key that names each look on the chart: a group's fill, red text for `breaks`, orange text for `mayBreak`, a blue border for the bug path and a dashed border for a loop. One state can carry a group and several marks, and for each property of its box the last `classDef` that sets it wins. With the first classDefs, which gave `breaks` and `mayBreak` a fill and `repeats` a purple border, a state in a colored group that breaks a rule lost its group color, and a state on the bug path that repeats forever lost its blue border, so the key named looks the chart didn't show. The fix gives each look a property that no later class sets: bug marks set only the text and the border, and `repeats` only the dashes.

## Key Finding: SC-4 (`marks.spock`, the Chart key's words)

The key in `report.md` says what each marked state breaks. Before statechart 1.8.0 it took the rules from the state's mark: a red line, "X breaks R1 and R2.", named every rule that a `breaks` state records, and an orange line, "Some cases of X break R1 and R2.", every rule on a `mayBreak` state. `breaks` needs only one rule that breaks in every state behind X, so the red line also named rules that break in only some of them. The orange line read as if the other cases of X break none of the rules, though each state behind X can break one of them.

- **Red line (`bug_key_red_line_names_partial_rule`, `14` states):** with one region and two rules, `s1` breaks `inv1` and `inv2` and `s2` only `inv1`. Both are drawn as `c1`, which gets `breaks` for `inv1`, and the red line also names `inv2`. Corpus case `RedNames` is the same chart: "past the start" stands for `x = 1` and `x = 2`, StillZero breaks in both and NotTwo only in `x = 2`.
- **Orange line (`bug_key_some_cases_without_a_fine_case`, `12` states):** in a full chart, `s1` breaks `inv1` and `s2` breaks `inv2`. `c1` gets `mayBreak`, and no state behind it is fine. Corpus case `SomeCases`: `x = 1` breaks NotOne and `x = 2` NotTwo.
- **Fix ([`mermaid.py`](../../../plugins/statechart/skills/statechart/scripts/backends/mermaid.py) `_breaks_in`):** the red line names only the rules whose `ChartBreak.always` holds, and the other rules go in a sentence that says each breaks in some of the states that the box stands for: "“past the start” breaks StillZero. NotTwo breaks in some of the states that “past the start” stands for." The model checks three claims: each rule on a red line breaks in every state behind the box (`key_red_means_every_state`), each rule in a "some" sentence breaks in at least one (`key_some_means_some_state`), and each recorded rule is on one of the two (`key_names_every_rule`). They hold over all four modes with one region and two rules (`fixed_key_two_rules`) and with two regions (`fixed_key_regions`), and are proved for unbounded states, regions, chart states and rules (`fixed_key_unbounded_proof`). The model checks which claim each rule is in, not the English of the sentences.
- **Negative control:** a key that only takes the partial rules off the red line, and puts them nowhere else, fails `key_names_every_rule` in `14` states.

## Re-run Commands

The unbounded proofs need `z3` on `PATH`.

```sh
spock check --no-cache notes/statechart/spock
spock prove --no-cache notes/statechart/spock/assumptions.spock --model fixed_unbounded_proof
spock check --no-cache notes/statechart/spock/assumptions.spock --model bug_false_together_claim
spock check --no-cache notes/statechart/spock/marks.spock --model bug_paths_mode_claims_breaks
spock prove --no-cache notes/statechart/spock/marks.spock --model fixed_unbounded_proof
spock check --no-cache notes/statechart/spock/marks.spock --model bug_key_red_line_names_partial_rule
spock prove --no-cache notes/statechart/spock/marks.spock --model fixed_key_unbounded_proof
spock check --no-cache notes/statechart/spock/chart_key.spock
```
