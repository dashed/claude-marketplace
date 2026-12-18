---
name: statechart
description: "Check a TLA+ model of a system that moves between states, such as a product flow, a protocol, or a service, with TLC or native everystate, and draw it as a Mermaid statechart in the words of the person who must decide whether the behavior is right. The report gives the shortest path to each state that breaks a rule. Use when the user runs /statechart, asks to model-check a state machine, flow, or protocol with TLA+, wants a statechart marking where a rule breaks, or wants a bug shown as a path through states. Not for unbounded inductive proofs, symbolic integer checking, Rust spock_trace test conformance, or typed spec refinement (spock), plain Mermaid diagrams needing no model check (mermaid-cli, show-me), or interactive HTML explainers (code-walkthrough)."
---

# Statechart

The chart shows how a system moves between states, in the words of the person who reads it. That person, the reader, decides whether the behavior is right.

## When to use `spock` instead

Prefer the **`spock`** skill over TLA+ / `statechart` when you do not need a Mermaid statechart and any of these apply:

- **Unbounded safety proofs (`spock prove`)**: bugs appear only beyond small finite constants (`N = 4+`, arbitrary items/workers/leases) and you want an inductive proof across all sizes rather than fixed-bound enumeration.
- **Symbolic & extreme-integer arithmetic (`spock check --symbolic`)**: checking large integer thresholds, timeouts (`Duration::MAX`), or overflow/wraparound/saturation properties that finite enumeration must shrink away. Because `--symbolic` and `spock prove` use **mathematical unbounded integers (`Int`)** rather than machine integers, explicitly model the production code's overflow bounds, modular wrapping, or saturating clamp semantics in the spec before claiming overflow, wraparound, or saturation is verified.
- **Continuous Rust test conformance (`spock_trace` + `tracing::Layer` + coverage gates)**: asserting inside `cargo test` or simulation suites that runtime executions match a spec and cover every action and field (`--require-all-actions`, `--require-all-fields`, exit `16`).
- **Typed refinement, fault-model matrices & CI spec suites (`refines`, traits, `spock check`)**: ensuring two implementations refine one canonical spec, checking one protocol against every implementation of a trait (an honest store, a lossy one), and running fast natively compiled model + proof regression suites in CI.

## References

Read the reference guide that matches your task before writing specs or views:

| Reference | Read when you need |
|---|---|
| [references/effective-tla-specs.md](references/effective-tla-specs.md) | Authoring accurate TLA+ specs from code: writer lists, guard provenance, non-atomic gaps, fields an external system publishes on its own and what an adapter sees between them (witness replay, a test generator's blind spots), `Assume_*` refusal probes, mutation checks, safety vs liveness, and common TLA+ traps |
| [references/large-models-and-views.md](references/large-models-and-views.md) | Over-budget strategies (two-config, `--chart-budget`/`--max-chart-states`, `--witness`, layered splits), writing readable Python `view.py` modules, parent lifting, parallel regions, and full-clause labels |
| [references/everystate-and-conformance.md](references/everystate-and-conformance.md) | Engine selection (`--engine auto\|everystate\|tlc`), verified TLC parity differences, `everystate -simulate`, and `everystate conform -trace run.jsonl` schema/flags |
| [references/examples/README.md](references/examples/README.md) | Locally verified `tlaplus/Examples` TLA+ reference specs (`TCommit`, `TwoPhase`, allocators, `EWD840`, `Simple`, `Paxos` tower) |
| [references/render.md](references/render.md) | Rendering `.mmd` files to light/dark SVGs with `pele@1.9.0` and styling `breaks`, `mayBreak`, `bugPath`, and `repeats` |

## Run

Work in a scratch folder outside the repo. Write a TLA+ spec and its config. Then run:

```sh
uv run --no-config --quiet --script <skill dir>/scripts/statechart.py SPEC.tla [--config FILE] [--view FILE] [--out DIR] [--chart-budget N] [--max-chart-states N] [--witness PRED] [--engine auto|everystate|tlc]
```

`scripts/statechart.py` is a Python 3.10 script with no dependencies, and uv finds or installs a Python for it. On macOS and Linux, `<skill dir>/scripts/statechart` runs the same command.

Engine selection (`--engine`): `auto` (default) prefers a working native `everystate` binary first (`EVERYSTATE` env var or `everystate` on `PATH` supporting `everystate java -version`), otherwise uses `TLA2TOOLS` (plus `JAVA`) when `TLA2TOOLS` is set, and otherwise installs or runs TLC and Java with mise (needing the network on first run). Pass `--engine everystate` to require the optional fast native Rust engine (`brew install mattzcarey/tap/everystate`, `npm install -g everystate`, or `cargo install everystate`) without JVM startup overhead, or `--engine tlc` to force Java TLC even when `everystate` is installed. Set `EVERYSTATE=/path/to/everystate`, or `TLA2TOOLS=/path/to/tla2tools.jar` and `JAVA=/path/to/java` (Java 11+). The report names the engine that checked: `TLC reached …` or `everystate reached …`.

Over-budget options:

- `--chart-budget N` raises the raw distinct-state cap for full `graph.dot` exploration (default `500`). When `--chart-budget` exceeds `500`, streaming projection caps the rendered quotient diagram at `--max-chart-states N` (default `200`) so a coarse `--view` collapses large models into a small chart without loading raw states into RAM.
- `--witness PRED` names a zero-arity state predicate in `SPEC.tla`. The command checks `~PRED` to find a shortest witness trace (`## Witness: PRED` in `report.md`), and merges it into the diagram when the model falls back to path-only charts.

## Write the spec

- Write each rule that the reader agrees to as an INVARIANT. A rule can be about a screen, a result, a stored value, or a message. If the model has no variable for a rule, add the variable. Never weaken a rule to make it hold.
- When a rule says that something must happen in the end, such as "TLC stops after the command dies", write it as a PROPERTY with `~>`, such as `Gone ~> check # "running"`. As an INVARIANT it breaks in each state between the event and the step that answers it. Define `Spec == Init /\ [][Next]_vars /\ WF_vars(Cleanup)` with `WF_vars` for each step that must happen when it can, and give `SPECIFICATION Spec` in the config. The report then gives the engine's counterexample, which ends in the states that repeat forever. TLC and everystate can pick different counterexamples for the same rule ([references/everystate-and-conformance.md](references/everystate-and-conformance.md)).
- Write `Next` as a disjunction of the actions, such as `YouPressPlay \/ YouPressStop`. If you do not, TLC names every step `Next`.
- A state with no step out breaks `NoDeadlock`, also when it is a correct end state. When an INVARIANT or a PROPERTY already has that name, the rule is `CHECK_DEADLOCK`. Add to `Next` an action that is true only in the end states and changes nothing, such as `Done == phase \in {"paid", "failed"} /\ UNCHANGED vars`, and give it a label in `step()`.
- Model one layer per spec rather than one large model that mixes a protocol, a domain lifecycle, and I/O details. Keep only the variables that the rules need, and use small constants. If the model still grows past the 500-state chart budget, you have three clean ways out without weakening rules: (1) use a **two-config pattern** — keep `Spec.cfg` for full exhaustive verification (e.g., larger bounds, no lossy symmetry) and a smaller `SpecChart.cfg` (`--config SpecChart.cfg`) with tighter constants or sound `SYMMETRY` to draw a full readable chart; (2) write a coarse `--view` that projects out sub-chart details and raise `--chart-budget N` with `--max-chart-states N`; or (3) add `--witness PRED` (a zero-arity happy-path predicate) or split the spec into an abstract layer and a detailed lifecycle.
- Cite guard provenance in a comment for every conjunct that restricts when an action can fire: name the code function and the check or early return that enforces it. When an action has several entry points, add the guard only if every entry point enforces it; otherwise keep the action permissive and note which entry point checks it. When no code check can be cited, either leave the action permissive (an over-approximation only risks a false bug caught by replay; an under-approximation hides real bugs) or isolate the restriction as an `Assume_*` operator (such as `Assume_NoUpgradeDuringTrial == ~trial`).
- Use `Assume_*` operators only in positive guard position (as a conjunct that relaxes the action when replaced with `TRUE`; parameterized operators such as `Assume_CanUpgrade(p)` work too). For each `Assume_*` operator, the command reruns TLC on every base-holding rule with that operator overridden to `TRUE` (bounded at 100,000 distinct states, plus a combined rerun for rules that survive every single relaxation when two or more `Assume_*` operators exist) and lists dependencies under `## Assumptions`.
- List writers for every modeled variable in a comment at the top of the spec: enumerate every code path that writes the variable and map each writer to an action, or say why it is left out.

## Pick the chart

You do the work that needs judgment: the words on each state and arrow, the phases and their colors, the title, and the report to the reader. Put your work in a Python view module, such as `view.py`, and give it with `--view`.

To show the reader's words, the view defines `state(vars)`. The value that `state()` returns picks the form:

- A string gives a flat chart: `def state(v): return "The card is charged" if v["paid"] else "You are paying, and the card is not charged yet"`
- A list gives parent states: `def state(v): return v["main"].split(".")`
- A dict gives one parallel region for each key: `def state(v): return {"Playback": v["playback"], "Volume": v["volume"]}`

`vars` is the state as JSON: a record, a sequence, or a function is a dict with string keys, so `v["pc"]["1"]` is `pc[1]`, and a set is a list. Write each label as "Write the labels" says.

The view can also define `step(action, from_, to)`. It gets the TLC action name and the values before and after the step, and it returns the label of the arrow. The steps between the same two chart states, with the same condition, share one arrow, and the command joins their labels with "or". Give two actions the same label when the reader does not need to tell them apart.

When a step can occur only in some conditions, end its label with the condition in brackets, in the reader's words, such as `you press play [while the file loads]`. In a regions chart, the command writes the condition on the other regions on the arrow, in the words of their labels, such as `[when Offline]`. Your brackets replace it, and two arrows from one state can then look the same. So in a regions chart, do not write brackets for a condition on another region. When a value that no label shows decides where a step goes, name the result in the label, such as "the roster read fails".

The view can also define these:

- `group(vars)` returns the name of a phase. Each chart state gets the color of its group. When the model states behind one chart state are in different groups, that state gets no color.
- `colors` is a dict that gives each group name a color class.
- `title` is a string that the chart shows at the top.

Start any other name in the view with `_`, such as `_LABELS`, or list the five names in `__all__`. The command refuses a view that defines a name it does not read. Imports do not count.

The command calls `state()` and `group()` at most once for each model state, and `step()` at most once for each step. The chart and the report both use those answers. So make each function depend only on its arguments.

The chart does not draw a step that stays in one label. Split a label when the reader must see such a step.

Aim for about 20 arrows or fewer, because a busier chart is hard to read. First return fewer states from `state()`. Give one label to values that act the same, and leave out a detail that the reader does not need, such as a call in flight whose return changes nothing. Keep each state of a bug path, and keep each mark. When a merge changes a `breaks` state to `mayBreak`, it hides where a rule breaks. Do not merge two states that break different rules, because the reader then cannot see which rule breaks where. When one step goes from many states to the same state, such as a crash that can happen at any time, put those states under one parent: `state()` returns a list such as `["The command is alive", "The command waits for TLC to finish"]`, and when each state under the parent takes the step, the command draws it once, from the parent. Do not shorten labels to make a chart less busy: a short label removes no state and no arrow. If the chart is still too busy, return `None` from `step()` for the steps that the reader does not need, such as a reset that every state has, or a step whose arrow repeats what other arrows show. Obey these rules when you hide steps:

- Keep each chart state reachable by arrows from a start state.
- Keep at least one arrow out of each chart state that has a step out in the model.
- Hide all the steps of an arrow, or none of them. When you hide only some, its condition gets narrower.
- In the hand-off, say which steps the chart hides.

## Write the labels

The reader reads the chart, and the paths in the report, without the spec or the code. A label of one or two words, such as "Killed" or "Cleaning up", makes the reader guess what was killed and what is cleaned up. Write each label as a clause of about 4 to 12 words:

- A state label says who does what, or what is true, in that state: "The command waits for TLC to finish", "You are paying, and the card is not charged yet", or "The lease is held, and the write is pending". Name each actor and each thing, such as the command, the janitor, or the card.
- A step label says who does what: "you press play", "the connect fails", or "SIGKILL or a crash ends the command". When the reader needs the result of a step, such as an exit code or a count, add it in parentheses: "TLC failed (exit 2)". Brackets are for conditions.
- Write each step label as one clause with no comma, so that the labels on one arrow still read as one sentence when the command joins them with "or": "TLC exits or the command kills TLC after Ctrl-C".
- Write in a label only what is true in each model state behind it. The marks show where a rule breaks, so do not write a rule as a fact: write "The command is dead, and TLC may still run", not "The command is dead, and TLC has stopped".
- Keep variable names, action names, and code out of labels.

Pele and Mermaid 11 wrap a label at about 200 pixels, so a full label makes a taller box, not a wider chart. Mermaid 10 does not wrap: render with Pele or Mermaid 11, or break the lines before you render, as the code-walkthrough template does. The chart text writes a semicolon as `#59;`, so use a comma. It writes a colon as `#58;`, which Mermaid 10 and 11 and Pele show as a colon, so a colon is safe in a label.

## Read the report

- In the chart, a state that breaks a rule has the class `breaks`. When only some model states behind it break the rule, it has the class `mayBreak`. The chart has no legend: `report.md` has a Chart key, which names each look on the chart (red text for `breaks`, orange text for `mayBreak`, a blue border for the bug path, a dashed border for a loop, a fill for each group) and, for each marked state, the rules that break there. A red line names only the rules that break in every model state that the box stands for. A rule that breaks in only some of them gets its own words, such as "NotTwo breaks in some of the states that “past the start” stands for". Show the key with the chart: `chart.md` has both ("Show the chart"). In a regions chart, a state gets a mark when each combination of region states that includes it can break a rule. When a combination can break a rule and none of its states has a mark, each state in that combination gets a mark.
- When the chart may not draw every state, the marks show only what the drawn states show. That is so above the chart budget, where the chart draws only the bug paths and the witness, when TLC stops the drawing run, and under a CONSTRAINT or an ACTION_CONSTRAINT when the view has `state()`, because the chart draws a state past the constraints only at the end of a rule's path. Then a state with no mark can still break a rule that breaks, and the report says so. Under the constraints, that is only a rule that breaks in a state past them that the chart does not draw, because TLC reports each such state. A chart state can also stand for model states that the chart does not draw, so it gets `mayBreak` at most, also when each of those states breaks the rule. Only when the view has no `state()`, so that each chart state is one model state, can it get `breaks`. In a regions chart, a state then gets a mark whenever the chart knows that a drawn state behind it breaks a rule, so it can have a mark even if no rule breaks in some of its combinations with the other regions, and the report says so. For complete marks, draw a smaller config of the model under the budget ("Show the chart").
- TLC goes past a state that breaks a rule, so the chart shows the states after a bug.
- Because TLC goes past bugs, a model with no limit on its states can run without end. Keep the constants small, or add a CONSTRAINT.
- With a VIEW or a SYMMETRY, TLC counts states that it treats as the same as one state, and the chart draws that one state. An arrow can lead to it rather than to the state that the step reaches, and the report says so. Use `SYMMETRY` only when the modeled values are truly interchangeable: an unsound symmetry assumption can hide bugs, and TLC's liveness (`PROPERTY`) checks are unsound under `SYMMETRY` — check `PROPERTY` rules without it.
- TLC checks the rules in each state past a CONSTRAINT or an ACTION_CONSTRAINT, but it does not explore that state or check it for deadlock. When TLC's shortest path for a rule ends in such a state, the chart draws that state, and the report gives that path. The chart does not draw the other states past the bound. A deadlock in such a state does not show. TLC also checks the rules after each step that an ACTION_CONSTRAINT excludes, also when it reaches the next state another way. When TLC's shortest path for a rule ends with such a step, the chart draws that step.
- The command checks the rules with TLC on the config as written, with one worker. When a rule breaks, the command removes that rule and runs TLC again, until no rule breaks. After the first break, each run stops at 100,000 distinct states, so that a large model does not run without end. When a run reaches that bound or stops on an error, the report lists the rules that it did not check under "Rules not checked", and the chart does not mark them. A rule that is not checked can hold or break. To check it, remove the rules that break from the config, or make the model smaller. The bound adds a module that changes TLC's order of the variables, so for a property TLC can find a different counterexample than a run without the bound.
- `tlc.out` is what TLC printed on the config as written. When the chart does not show the bug path of a rule that breaks, `tlc-RULE.out` is what TLC printed for the run that found it. When TLC repeats its first warning, plain TLC prints it twice, but `tlc.out` shows it once, because TLC leaves the second copy out of the output that this command reads. That happens only when Java runs with `-XX:+UseParallelGC`, since otherwise TLC's first warning is its advice to pass that flag, which it prints once.

## Show the chart

Show `chart.md` to the user: it is `chart.mmd` in a `mermaid` code block, then the Chart key from `report.md`. Paste `chart.md` wherever Markdown renders, such as a pull request description or an issue, so the key goes with the chart, since `chart.mmd` has no key. Where only Mermaid text goes, such as mermaid.live or Pele, use `chart.mmd` and give the key beside it. By default, the chart has a budget of 500 states, counted on the config as written. Above that, the chart draws only the bug paths (plus the witness path when `--witness PRED` is passed), so its marks cover only those states ("Read the report"), and when neither exists, the command writes no `chart.mmd` or `chart.md`. It still checks each rule, and the report gives the state count and each path.

To handle larger state spaces:

- **Two-config pattern**: keep `Spec.cfg` for full verification and run `--config SpecChart.cfg` with smaller constants for a full chart.
- **Quotient projection**: pass `--chart-budget N` with a coarse `--view` so streaming projection merges raw states into at most `--max-chart-states` diagram states (default `200`).
- **Witness trace**: pass `--witness PRED` so over-budget runs include the shortest happy-path trace in both `chart.mmd` and `report.md`.
- **Simulation & trace conformance (with `everystate`)**: for huge specs beyond exhaustive checking, `everystate -simulate num=N Spec.tla` samples random behaviors; to check real implementation execution logs against the spec, run `everystate conform -trace run.jsonl Spec.tla` (supporting `-hidden N`, `-stutter`, `-behavior`, `-json`).

In an explainer page, the code-walkthrough skill embeds `chart.mmd` unchanged, teaches the reader to read it, and walks each bug path; its `references/state-models.md` gives the steps.

Render charts with Pele. When the user asks for an image, or a chart is too large to read as text, follow `references/render.md`. Do not use a different renderer unless the user asks for it.

## Hand off

Give each chart with its Chart key (`chart.md`) to the person who must decide. Add one line for each bug: the rule, the reader's sentence for that rule, and the path as the report numbers it. Say what the model leaves out, list each guard still marked as an assumption (and whether a refusal probe covered it), and list each omitted variable writer. Give the command that makes the files again, with a new `--out` folder.

When the model describes code, replay each bug path against the real code, as a test or a live repro, one step for each action (or validate recorded JSONL traces automatically with `everystate conform -trace run.jsonl Spec.tla`). If a bug does not occur, think that the model is wrong until you show that it is not.

A clean run has the opposite trap: every rule holding in the model does not prove the code is bug-free. It holds only for the finite constants and assumptions in the spec, and a rule can pass vacuously if an overly tight guard stops the risky action or state from ever being reached. Pair bug-path replay with refusal probes: for each guard marked as an assumption — starting with any `Assume_*` operator that `report.md` shows a rule depends on under `## Assumptions` — test the action against the real code in a state the guard excludes; if the code allows it, drop the guard and rerun. Check the chart as well to confirm that the expected states and failure actions actually appear (when a rule passes suspiciously cleanly, temporarily break the design or add a reachability check to verify the risky path is reachable, or run `--witness PRED`), and state the model's key assumptions (such as atomicity, bounds, or unmodeled failures) in the hand-off.

When the code under test is an adapter or a scheduler fed by a system that publishes fields on its own, the model and the test generator can both skip the states between those updates, so every rule holds and every generated trace conforms. Compare the model's actions with the generator's schedules, replay a `--witness` for each in-between state that matters with the adapter polling after every step, keep one trace that no generator wrote, and in the hand-off separate what the model verified from what runs of the code showed ("Independently Published Fields and the Adapter's View" in [references/effective-tla-specs.md](references/effective-tla-specs.md)).

When checking a fix or follow-up change, read the changed code again rather than patching the old spec, and re-audit every guard on, and every writer of, any variable that the fix newly reads.

Use the `spock` skill instead when the user prefers writing statically typed `.spock` specs with native compilation (`spock check`), unbounded inductive proofs (`spock prove`), bounded SMT symbolic checks (`--symbolic`), spec refinement checks (`refines`), or `spock trace` / `spock_trace` validation without needing a Mermaid statechart diagram.

Use the `abstraction-discovery` skill when multiple bugs, distributed writers, or caller-enforced guards point to redesigning and enforcing a deeper abstraction (combining `statechart`, `spock` refinement/proofs, and code deletion) rather than applying a piecemeal fix.

Use the `implementation-simplification` skill when using `Assume_*` sensitivity, `--witness` reachability checks, and `spock` implication/refinement proofs to verify that redundant guards, derived state, locks, or premature abstractions can be safely deleted.

## Credits

Adapted from the [statechart](https://github.com/cursor/plugins/tree/main/pstack/skills/statechart) skill in Lauren Tan's pstack plugin for Cursor, licensed under MIT (`LICENSE` at the plugin root), at commit `b7b93c36be`. This repository maintains its own version. Its command is Python rather than TypeScript, its views are Python modules, and `step()` hides a step by returning `None`. Its process lifecycle was changed after checking a model of it with this skill ([notes](https://github.com/dashed/claude-marketplace/tree/master/notes/statechart)): the janitor starts before the command makes its folders, the worker stops its own check when the command dies, and a reader of stdout that goes away no longer changes the exit code. It also adds optional native [everystate](https://github.com/mattzcarey/everystate) engine support (`--engine`, streaming quotient projection via `--chart-budget`/`--max-chart-states`, and `--witness`), trace conformance guidance, cross-routing to `spock`, "Use when" triggers in place of `disable-model-invocation: true`, and guidance on rules that must hold in the end, layered models and `SYMMETRY`, false negatives / vacuous passes, full labels, guard provenance, writer lists, refusal probes, and `Assume_*` sensitivity reruns.
