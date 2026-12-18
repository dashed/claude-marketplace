# Changelog - statechart

All notable changes to the statechart skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.8.0] - 2026-12-17

### Added
- `chart.md`: the chart in a `mermaid` code block, then its Chart key, so that a pull request description, an issue or any page that renders Markdown gets both in one paste. `chart.mmd` stays as it was, for Pele and code-walkthrough. `SKILL.md` says to show `chart.md`, and to give the key beside `chart.mmd` where only Mermaid text goes.
- Corpus cases `RedNames` and `SomeCases`, recorded with everystate, for the two wrong key lines below.

### Fixed
- The Chart key said more than the marks do. A red line named every rule that a red state records, though a state is red when only one rule breaks in every model state that it stands for: "“past the start” breaks NotTwo and StillZero", where NotTwo breaks only at `x = 2`. An orange line, "Some cases of X break R1 and R2", read as if the other cases break none of them, though in `SomeCases` each state that X stands for breaks one. The red line now names only the rules that break in every state that the box stands for, and each other rule says so: "“past the start” breaks StillZero. NotTwo breaks in some of the states that “past the start” stands for." and "NotOne and NotTwo each break in some of the states that “past the start” stands for."
- `notes/statechart/spock/marks.spock` (SC-4) reproduces both wrong lines from the marks, and proves for any number of states, regions and rules that the new key puts each rule in the right claim, every state or some (`159/159`). It does not check the English.


### Added
- `references/effective-tla-specs.md`: "Independently Published Fields and the Adapter's View" ([issue #9](https://github.com/dashed/claude-marketplace/issues/9)). A model and a test generator can both change several fields in one step and so miss the states between them. It says to separate facts from decisions, name each poll after its situation, record a `--witness` for each in-between state and replay it with the adapter polling after every step, compare the model's actions with the generator's schedules, keep one trace that no generator wrote, give progress a rule and a mutation that refuses, and say what was verified where.
- `notes/shared-blind-spots`: the worked example, checked with everystate and spock. Replaying the base-stale witness with one poll at the end lets the old adapter pass; with a poll after every step, it fails.

### Changed
- `references/effective-tla-specs.md`: the writer inventory counts the external systems that publish fields on their own, and asks what makes a snapshot of several fields atomic.
- `SKILL.md`: a paragraph on adapters fed by a system that publishes fields on its own, next to the refusal-probe advice.

## [1.6.0] - 2026-12-12

### Changed
- The chart has no Legend: a box named "Legend" inside the state diagram looked like part of the model, and most of its entries matched nothing, because only `breaks` and `mayBreak` had a `classDef`. `report.md` now has a Chart key that names each look and what it means, one entry per marked state with the rules that break there (`- Red text: “3” breaks AtMostTwo and NotThree.`), rather than one "Breaks A or B or C" for all of them.
- `chart.mmd` has a `classDef` for every class it uses: the group colors, `bugPath` and `repeats` too, so GitHub, Obsidian and mermaid.live show every look that the key names.
- Each look is a property that no later class sets: `breaks` and `mayBreak` set the text and the border but no fill, so a group's color still shows under them, and `repeats` sets only the dashes, so the bug path's blue border still shows under it. `references/render.md`'s CSS follows the same rules, with `!important` on the group colors now that Pele gets them as `style` attributes.
- `SKILL.md` and `references/large-models-and-views.md` say to show the report's key with the chart.

### Added
- `notes/statechart/spock/chart_key.spock` (SC-3): checks every set of marks one state can carry. With the first key's classDefs it finds a group's fill lost under `breaks` and the bug path's border lost under `repeats`; with the fixed ones every look the key names shows.

## [1.5.9] - 2026-12-11

### Changed
- `SKILL.md`: the `spock` cross-route names traits (one protocol checked against every implementation of a part) and `spock check`, which replaced `spock test` in spock 0.14.0.

## [1.5.8] - 2026-12-07

### Changed
- `references/everystate-and-conformance.md` links to everystate's `CONFORMANCE.md` on GitHub, in place of a path on one machine.
- `scripts/js.py` and `scripts/frontends/config.py` write the byte order mark as `"\ufeff"`, not as an invisible character. The strings are the same.

## [1.5.7] - 2026-12-07

### Fixed
- A colon in a label no longer breaks the chart. `chart.mmd` wrote a colon in a state's text, an arrow's label or a Legend entry as it was, and Mermaid 10.9.3 (which the code-walkthrough template loads) and Mermaid 11 both fail to parse it, so a page showed every statechart as an error graphic ([#8](https://github.com/dashed/claude-marketplace/issues/8)). Labels now write every colon as `#58;`, which Mermaid 10 and 11 and Pele 1.9.0 show as a colon (`backends/mermaid.py`). The title and charts with no colon in a label are unchanged.

### Changed
- `SKILL.md` says that a colon is safe in a label.

## [1.5.6] - 2026-12-03

### Fixed
- A chart that may not draw every state no longer marks a chart state `breaks` ("every state behind it breaks the rule") from the drawn states alone. Forced paths mode on a buggy `TCommit` marked `committed` `breaks TCConsistent`, where the full chart marks it `mayBreak`.
  - Affected charts: paths mode (over the chart budget, with or without a witness), a drawing run that TLC stopped, the fallback after `--max-chart-states`, and a full chart under a `CONSTRAINT` or `ACTION_CONSTRAINT` whose view has `state()`, because TLC checks states past the constraints but the chart draws one only when it ends a rule's path.
  - On those charts a chart state gets `mayBreak` at most. A view with no `state()` keeps `breaks`, because each chart state is then one model state. No region state counts as clean, so a region state can have a mark even if no rule breaks in some of its combinations with the other regions.
  - A Legend entry with no class and `report.md` say that a state with no mark can still break the rules that break. Under constraints they name only the rules that a checked state the chart does not draw breaks, and `report.md` says the chart draws such a state, or an excluded step, only at the end of a rule's path, with only that path's step into it.
  - Charts that draw every state, charts under constraints whose view has no `state()`, and streamed projection of a whole `graph.dot` are unchanged.
- For a stopped drawing run, the new sentence replaces "The chart marks only the deadlock that TLC reports, because the drawing run stopped before it reached every state." The corpus cases `CounterGuard` and `TypeGuard` gain the new sentence and Legend entry; `CounterView` (constraints and a merging view) marks `odd` `mayBreak` in place of `breaks`, and its report says why.
- `notes/statechart/spock/marks.spock` models the marks: the old rule's false `breaks` as counterexamples in paths mode, after a stopped drawing and under a constraint, and the fixed rule and every new report sentence proved (`164/164` unbounded obligations).

### Changed
- `SKILL.md` (`## Read the report`, `## Show the chart`), `references/large-models-and-views.md`, and `references/render.md` describe what the marks mean in a chart that may not draw every state.

## [1.5.5] - 2026-12-03

### Fixed
- `report.md` names the engine that checked: `everystate reached …`, `everystate's counterexample is in …`, and `## everystate stopped` when everystate ran, in place of sentences that said TLC. Reports from TLC are unchanged.

### Changed
- `references/everystate-and-conformance.md` lists counterexamples for rules that must hold in the end as a known difference from TLC: the engines can pick different runs, as on `notes/statechart/lifecycle/CommandRun.tla`.

## [1.5.4] - 2026-12-03

### Added
- Cross-link from `## Hand off` in `SKILL.md` to `implementation-simplification` for pairing `Assume_*` sensitivity, `--witness` reachability, and `spock` implication/refinement proofs to safely delete unnecessary production machinery.

## [1.5.3] - 2026-12-03

### Fixed
- `scripts/run.py` (`check_assumptions`): exclude rules in `ac.not_checked` (100,000-state bound or TLC stop) alongside `ac.broken` when selecting `remaining` rules for the combined `all` relaxation run, preventing false `"<rule> holds only under ... together"` reports (found via `notes/statechart/spock/assumptions.spock`, regression-tested in `tests/test_statechart.py`).

## [1.5.2] - 2026-12-02

### Added
- Cross-link from `## Hand off` in `SKILL.md` to `abstraction-discovery` for verification-guided redesign beyond local fixes.

## [1.5.1] - 2026-12-02

### Changed
- `--engine auto` (default) now prefers a working native `everystate` binary (`EVERYSTATE` env var or `everystate` on `PATH` supporting `everystate java -version`) first when available, before falling back to `TLA2TOOLS` or `mise` Java TLC (`--engine tlc` forces Java TLC).

## [1.5.0] - 2026-12-02

### Added
- `references/examples/` verified `tlaplus/Examples` TLA+ corpus (`11/11` models verified live with both `everystate` and `statechart.py --engine everystate`: `TCommit`, `TwoPhase`, `SimpleAllocator`, `SchedulingAllocator`, `AllocatorRefinement`, `SyncTerminationDetection`, `EWD840`, `Simple`, `MCConsensus`, `MCVoting`, `MCPaxos`), indexed in `references/examples/README.md` and linked from `SKILL.md` and `references/effective-tla-specs.md`.

## [1.4.1] - 2026-12-02

### Fixed
- Clarified in `SKILL.md` and `references/large-models-and-views.md` that routing overflow/wrapping/saturation checks to `spock check --symbolic` / `spock prove` requires modeling machine-integer bounds, wrapping, or saturation explicitly because `spock` SMT modes use mathematical unbounded `Int`.

## [1.4.0] - 2026-12-02

### Added
- `references/` authoring guides (`effective-tla-specs.md`, `large-models-and-views.md`, `everystate-and-conformance.md`) alongside `render.md`, linked via `## References` in `SKILL.md`.
- Curated `tlaplus/Examples` reference corpus section in `references/effective-tla-specs.md`.
- `## When to use spock instead` and updated frontmatter triggers routing unbounded inductive proofs, symbolic integer bounds, Rust `spock_trace` conformance, and typed refinement checks to `spock`.

## [1.3.0] - 2026-12-02

### Added
- `--engine auto|everystate|tlc` and `EVERYSTATE` env var support: automatically uses a native `everystate` binary (`everystate java`) when `TLA2TOOLS` is unset (and `--engine everystate` requires it, `--engine tlc` forces Java TLC).
- Streaming `graph.dot` quotient projection (`passes/stream.py`) enabled via `--chart-budget N` and `--max-chart-states N` (default `200` when `--chart-budget > 500`), collapsing large raw graphs through a coarse `--view` without loading raw states into RAM; preserves the exact `<= 500` corpus path when unset.
- `--witness PRED` zero-arity state predicate option (`backends/cfg.py`, `passes/paths.py`, `passes/label.py`, `backends/report.py`) to extract a shortest witness trace (`## Witness: PRED`), merge it into over-budget path charts, and render `chart.mmd` even on clean over-budget runs.
- `SKILL.md` updates covering the two-config pattern (`Spec.cfg` + `SpecChart.cfg`), `everystate -simulate num=N`, `everystate conform -trace run.jsonl`, and cross-routing to `spock`.

## [1.2.0] - 2026-11-27

### Added
- `SKILL.md` adds guard provenance, per-variable writer lists, refusal probes for assumption guards, and re-auditing variables newly read by a fix.
- `Assume_*` sensitivity reruns: for every first-order `Assume_*` operator in the spec not already overridden in the config, the command generates `ChartAssume`, reruns TLC on base-holding rules with that operator overridden to `TRUE` (plus a combined rerun when two or more exist) behind the 100,000-state bound, and reports dependencies under `## Assumptions` in `report.md` without changing the exit code.
- Dogfooded on `statechart` itself in `notes/statechart/lifecycle/CommandRunAudited.tla` and `notes/statechart/assumptions/AssumeCheck.tla`.

### Fixed
- `scripts/statechart.py`: read `report.md` from `stage/done` before `_rename(done, dest)` and close/guard `devnull` in `_print()`, fixing a TOCTOU bug where a post-rename `OSError` could exit `2` after `--out` was already published (`test_report_is_read_before_dest_is_published`).

## [1.1.0] - 2026-11-26

### Changed
- `SKILL.md` has a "Write the labels" section: each state and step label is a clause of about 4 to 12 words that says who does what or what is true, names each actor and thing, and gives a result that the reader needs in parentheses ("TLC failed (exit 2)"). A step label has no comma, because the command joins the labels on one arrow with "or". A label states only what is true in every model state behind it, never a rule. The examples are full labels ("You are paying, and the card is not charged yet"), not one word ("Paying").
- To make a chart less busy, `SKILL.md` says to merge states or move a step that many states share to a parent state, never to shorten labels. Pele and Mermaid 11 wrap long labels; Mermaid 10 does not.
- `notes/statechart/lifecycle/view.py` uses full labels and puts the live states under "The command is alive", so a SIGKILL is one arrow: 14 arrows instead of 22 in the fixed model.

## [1.0.0] - 2026-11-26

### Added
- Initial addition to the marketplace: a skill that checks a TLA+ model with TLC and draws it as a Mermaid statechart in the reader's words. The agent writes the spec and a Python view module (`state()`, `step()`, `group()`, `colors`, `title`); the command marks each state that breaks a rule (`breaks`, `mayBreak`), gives the shortest path to each one, re-runs TLC with each broken rule removed until none breaks, and lists the rules it could not check.
- Adapted from the [statechart](https://github.com/cursor/plugins/tree/main/pstack/skills/statechart) skill in Lauren Tan's pstack plugin for Cursor (MIT), at commit `b7b93c36be`. Its MIT `LICENSE` is at the plugin root. This repository maintains its own version.
- The command (`scripts/statechart.py`) is Python 3.10 or later, standard library only, run with `uv run --script`; the original is TypeScript. `scripts/js.py` keeps the output's JavaScript rules for string order, whitespace, JSON text and object key order. Ported, it wrote byte-identical files to the TypeScript on the original 33-spec corpus (replayed and with real TLC 1.7.4), on 20,000 random charts, and on 30,000 random values, configs and Mermaid labels.
- `make test-statechart` runs ruff, ty, and `tests/test_statechart.py`: the corpus replayed with no TLC or Java (chart, report, exit code and TLC configs), real TLC on each spec when `TLA2TOOLS` is set, and the command's lifecycle paths.
- `SKILL.md` says to write a rule that must hold in the end as a PROPERTY with `~>` and weak fairness, not as an INVARIANT, which breaks between the event and the step that answers it.
- `SKILL.md` also covers splitting oversized models by layer, `SYMMETRY` caveats (unsound symmetry hides bugs; liveness `PROPERTY` checks are unsound under `SYMMETRY`), and checking clean runs for vacuous passes and stated assumptions.
- `notes/statechart/` holds a TLA+ model of the command's own lifecycle, checked with this skill, and what it found.
- `references/render.md` renders charts to SVG with the npm package `pele@1.9.0`.

### Changed
- A view is a Python module rather than JavaScript. It gets each state as JSON, as dicts and lists. `step()` hides a step by returning `None`. Names that the command does not read start with `_` or are left out of `__all__`, and the errors about a view name Python values.
- The lifecycle differs from the original's, after the model above: the janitor starts before the command makes its folders and learns the worker's pid after, the worker kills its own process group when the command's pipe closes, cleanup kills a worker that still runs, and a reader of stdout that goes away no longer changes the exit code. In the original, a SIGKILL in the 4 ms of startup could leave TLC running or folders behind; in the first Python port, a closed stdout made the command exit 120 after it wrote its files, and a janitor that failed to start left TLC running.
- `disable-model-invocation: true` is removed, because it blocks the Skill tool even when the user asks for the skill in a message. The `description` gains narrow "Use when" triggers (`/statechart`, model-checking a state machine or protocol with TLA+ or TLC, a bug as a path through states) and a "Not for" clause that sends plain Mermaid diagrams to mermaid-cli or show-me and explainer HTML files to code-walkthrough.
- `SKILL.md` ends with a `## Credits` section that records the source and these changes.
