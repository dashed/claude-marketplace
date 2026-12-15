# Changelog - spock

All notable changes to the spock skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.7.2] - 2026-12-15

### Changed
- `references/effective-specs-and-proofs.md`: how to make `spock lint` confirm each kind of harmless warning before setting it aside. For a step only a bug model reaches, lint a copy whose bug model has `invariants = []` and no `expect`: the warning becomes a note naming that model. Checked on both such warnings in `notes/` and on a two-state spec, so that kind is now tested, not inferred.

## [1.7.1] - 2026-12-15

### Added
- `references/trace-validation.md`: each language's `mode = drive` helper and `mode = dst` kit, by name and by path under upstream's `plugins/` at the `v0.18.0` tag; which packages are on a registry (npm's `vitest-spock` and `tear-spock`, and crates.io's) and which aren't; a pinned `pip install` line for Python (upstream's has no tag); and what the manifests' own versions don't mean. The Python drive helper was installed with that line and run under spock 0.18.0 on the pool example: it passes, and its two bugs diverge.
- `references/effective-specs-and-proofs.md`: how to read a `spock lint` warning that isn't a gap. All 18 warnings in this repository's `notes/` were a constant that switches an action off while a sibling model takes it, a step only a bug model reaches past its first violation, an arm only another file's model takes, or a `require let Some(..)` that never refuses.
- `SKILL.md`, `references/cli-and-json.md`: draw an example run with `spock trace gen spec.spock --model fixed | python3 scripts/trace_to_mermaid.py`.
- `tests/fixtures/spock/v0.18/`: real 0.18.0 reports from `spock test` (passing and failing), `spock test --list`, `spock lint`, `spock migrate` and `spock trace gen` (`--json` and its lines).

### Changed
- `SKILL.md`'s workflow step 5 runs `spock lint` first: a dead action or arm is a step the invariants never see. Then break the design on purpose, since lint doesn't find an invariant that can't fail.
- `references/testing-real-code.md`: an `{"error": ".."}` reply to a step the model enables fails the test as `error`, not `diverges`; to a `disabled_every` probe it counts as a refusal (checked by recording a driver's traffic).
- `references/cli-and-json.md`: one `spock trace gen` trace on stdout is bare JSON lines; the `generated N trace(s)` line and `--- trace N ---` headers come only with `--count` above 1 or `--out`.

### Fixed
- `scripts/trace_to_mermaid.py` drew any JSON object it didn't recognize as one state, so the reports of spock 0.18's `test`, `test --list`, `lint`, `migrate` and `trace gen --json` came out as one box of their fields, with exit 0. A run's line may now have only `action`, `args` and `state`, as `spock trace` requires; another key is refused, named as spock names it. Each 0.18 report gets an error that says where to get a run, and so does `trace gen --count N`'s text. A test runs `spock trace` on the same lines and checks that the script refuses exactly the lines spock does.

## [1.7.0] - 2026-12-14

### Added
- `references/testing-real-code.md`: spock 0.18.0's `test` blocks and `spock test`. Covers when to use it rather than `spock trace` on a suite's own logs, every key with its default, how the project root and each runtime are found, flags and exit codes, the `mode = drive` stdio protocol (`reset`, `step`, `quit`; `took`, `refused`, `unsupported`; `disabled_every`; `ddmin` shrinking), `mode = dst` (native simulations, `.wasm` guests in spock's WASI host, injected faults, `/dev/spock_ctl`), and what a pass does and doesn't show.
- `references/examples/testing/`: `pool.spock`, a two-slot pool with eight `test` blocks, with a Python drive driver, a Python dst simulation and a Rust WASI guest. Bug variants `expect = diverges`, and `pool_overbook_unprobed` shows a bug that passes until `disabled_every` probes it. All eight pass on 0.18.0 (six with `--runtime python`, without building the guest).
- `references/cli-and-json.md`: every 0.18 command (`test`, `trace check`/`gen`, `lint`, `migrate`, `daemon`, `mcp`, `x`), what 0.18 removed, the flags that are hidden but still accepted (`--ignore-expect`, `--no-coi`, `--no-por`, `--dump-smt`), memory limits (`--max-memory`, `$SPOCK_MAX_MEMORY`, the host's free-RAM floor, exit `150`, not cached), and exit codes and `--json` shapes for each command.
- `references/effective-specs-and-proofs.md`: running `spock lint` (what each rule finds, that it misses an invariant that can't fail, and that it exits 0 with warnings), `spock test` in the verification-mode table, and checklist items for views and fields that only grow.
- `references/language-reference.md`, `language-guide.md` and `refinement-and-liveness.md`: `view = State::v;` (RFD0007), now checked, and that a view which drops a field a rule reads can hide a violation without a warning; the `test` item in the grammar; `spock migrate` for coming from TLA+; and the 0.18 language changes (an empty `{}` refused as a `Seq`, single rounding of `f16`/`f8` literals, the index hint for a quantifier over a `Seq`, no `let` before a temporal formula).
- `SKILL.md`: a "Test the real code" section, `lint`, `migrate`, `daemon`, `mcp` and `x` in the command table, exit codes for `test` and `lint`, the `view` setting, and three mistakes: `spock test` on a spec with no `test` blocks exits 0 and checks nothing, an old command name (`spock types f.spock`) is read as a path and exits 150, and state counts compared without `--exact`.
- `references/migrating.md`: upgrading specs and scripts to 0.18, with the message and exit 0.18.0 gives for each of 16 old forms, the changes in each release from 0.13 on (upstream's `docs/migration.md` stops at 0.17 and still calls `spock test` a usage error), and a `spock migrate` workflow checked on 17 TLA+ specs against everystate (16 match its distinct-state counts; one needs a hand edit).
- `references/effective-specs-and-proofs.md`: "Facts, Decisions, and the Generator's Blind Spots" ([issue #9](https://github.com/dashed/claude-marketplace/issues/9)): don't take a flag the code computes as a fact, name a decision after its situation so coverage counts the states between fields, a progress rule with a mutation that refuses, pooled coverage over a generated suite, `mode = drive`, a run no generator wrote, and what was verified where. Its worked example is `notes/shared-blind-spots`.
- `tests/fixtures/spock/v0.18/trace_run_bad.json`: a 0.18 diverging trace report, which adds the matched prefix's `coverage`; `scripts/trace_to_mermaid.py` draws it as before.

### Changed
- Recalibrated for spock 0.18.0, released on 2026-12-14 and checked with a build of the `v0.18.0` tag. `SKILL.md` installs it from crates.io (`cargo install --locked spock-cli --version 0.18.0`) or npm, and `references/trace-validation.md` takes `spock_trace` and `tear_spock` 0.18 from crates.io; the crates.io build gives the same results as the tag's, and the published `spock_trace` has the tag's features.
- `SKILL.md`'s workflow: keep the facts the environment writes (a step per field it can publish alone) apart from the code's decisions, check that eligible work is taken with a mutation that refuses it, and compare a test generator's schedules with the model's steps ([issue #9](https://github.com/dashed/claude-marketplace/issues/9)).
- `spock types` is `spock x types`; `spock generate` is gone, and `references/trace-validation.md` says what comes nearest (`spock trace gen`, `spock lint`, `spock test` drive mode).
- `--require-all-fields` no longer counts `#ghost` fields in 0.18 (it did in 0.17).
- All 22 earlier example models give the same outcomes, distinct-state counts and depths on 0.18.0 as on 0.17.0, with and without `--exact` (compared with a build of the `v0.17.0` tag).
- `SKILL.md` stays at 500 lines: the traits section is shorter, and lines that repeated a table row or a reference are gone.

### Fixed
- The caution about counterexamples found under the partial-order reduction: 0.18.0 searches again without it when a check doesn't end `ok`, so the counterexample is a shortest one with the right step names ([leostera/spock#58](https://github.com/leostera/spock/issues/58)). Reduced counts are still reported for passing models.
- A lasso no longer takes detours ([leostera/spock#59](https://github.com/leostera/spock/issues/59)); `references/refinement-and-liveness.md` says to read a lasso from 0.17 or earlier as a violation, not the shortest one.

## [1.6.0] - 2026-12-12

### Added
- `references/language-reference.md`: spock 0.17.0's `Rational` (constructors, methods, JSON, SMT limits), `#ghost` fields and the errors that keep them out of guards, arguments and real fields, built-in `Result<T, E>` and `?`, `match` guards, struct destructuring, generic top-level `fn`s, the combinators each collection has (`fold` and `find` only on sequences), and relations (`closure`, `rclosure(nodes)`, `reachable(a)`, which includes `a`).
- `SKILL.md`: the 0.17 types (`Rational`, `Result`, floats and text now released), ghost fields, generic `fn`s, combinators and relations, and a migration row for closures.
- `references/effective-specs-and-proofs.md`: modeling rows for fractions (`Rational`) and for history only a rule needs (ghost fields), and upstream's nine 0.17 examples.
- `references/cli-and-json.md` and `references/trace-validation.md`: how `Rational` and ghost fields are written in JSON, `spock types` and traces; unread ghost fields left out by the reductions; and what `main` after the tag adds (`test` blocks, `spock trace check|gen|drive`, `spockd`, `spock mcp`, `spock migrate`), unreleased and not covered.
- `references/proofs-and-symbolic.md`: linear `Rational` invariants prove; a product of two `Rational`s is refused.
- `scripts/trace_to_mermaid.py` prints a list of pairs whose keys repeat as pairs, `{(A, B), (A, C)}`, not as a map; a 0.17 fixture (`tests/fixtures/spock/v0.17/relations.spock`) with a relation, a `Rational` and a ghost field.

### Changed
- Recalibrated for spock 0.17.0, checked with a build of the `v0.17.0` tag (`main` after it doesn't build). `SKILL.md` installs it.
- Every `|s: State| ..` closure in the docs and examples is `fn(s: State) { .. }`, which 0.17.0 requires. The examples changed only there: `spock fmt` gives the same file for each, before and after. All `22/22` models pass with the same counts.
- `references/traits-and-composition.md`: a top-level `fn` may be generic since 0.17; generic methods and actions parse but fail with `there's no type T`; a constructor infers its type arguments from the expected type, a trait's action still needs `::<..>` or a typed `let`.

### Fixed
- `references/trace-validation.md` and `references/effective-specs-and-proofs.md`: `--require-all-fields` counts ghost fields, which a trace never logs, so the skill names the real fields with `--require-fields` for a spec that has them.
- The partial-order reduction caution names 0.17.0 too, and links [leostera/spock#58](https://github.com/leostera/spock/issues/58).

## [1.5.0] - 2026-12-11

### Added
- `references/traits-and-composition.md`: putting a part that can fail behind a `trait` and checking a spec against each implementation. Covers `impl Trait for`, `any Trait` fields, `self` that consumes and `&self` that borrows, `spec fn`, the five compile errors that keep a trait honest (each quoted), a model checked once per implementation the file imports (`every_store[..=Lossy]`) or naming one, keeping a bug implementation in its own file, generics with `::<..>`, helper actions that return values, `::` and selective imports, and what `spock trace`, `spock types` and the JSON reports do with a trait.
- `references/examples/store.spock`, `acked_writes.spock` and `acked_writes_liar.spock`: a `Store` trait with `Mem`, `Lossy` and `Liar` implementations, a client checked against the first two, and a bug model that names `Liar`. All `22/22` models in `examples/` pass, and acknowledging a lost write breaks only the `Lossy` models.
- `SKILL.md`: a "Composing specs with traits" section; `possibly_fair` and success witnesses; the default state-space reductions and `--exact`; `spock init`, `spock lsp` and `spock.toml`; the JSON lines on stderr under `--json`; `spock_trace` `turmoil` simulations, `tear_spock` / `tear-spock`, and the test-runner packages for 11 frameworks.
- `references/cli-and-json.md`: `--coi`, `--por`, `--reduce`, `--exact`, `--config`, `--no-config` and `--no-gpu`; `spock init` and `spock lsp`; the `note`, `diagnostic` and `error` lines on stderr; `witnesses`; how `String`, `Char`, floats and `any Trait` fields are written in JSON.
- `references/trace-validation.md`: the `plugins/<registry>/<package>/` packages, `spock_trace`'s `turmoil` feature, and Tear's model-based and property-based bridges.
- `references/language-reference.md`: `trait`, generics, `any Trait`, `&self`, selective imports in the grammar; `String`, `Char`, `f8` … `f64` and closures, which are on `main` after 0.16.0.
- `scripts/trace_to_mermaid.py` draws a passing `possibly` or `possibly_fair` report's witness (`--witness NAME`, else the first), and skips the JSON lines spock writes on stderr, so `2>&1` input works.

### Changed
- Recalibrated for spock 0.16.0, checked with a build of upstream `main` at `fb6b99b`. `SKILL.md` installs it, and its table lists what a spec written for 0.13.0 must change.
- `spock test` (removed in 0.14.0, now exit 2) is `spock check` everywhere; module paths are `use lib::other`, which 0.16.0 requires.
- The "Coming from TLA+" table moved from `SKILL.md` to `references/language-guide.md`, with a row for a module parameter swapped per `.cfg`, which a trait replaces. `SKILL.md` is 499 lines.
- `references/refinement-and-liveness.md`: `possibly_fair`, the one branching operator a model with `fairness` accepts, and witnesses.
- `references/effective-specs-and-proofs.md`: a dependency that may fail is modeled as a trait with an implementation per failure.

### Fixed
- `--json-out` is not documented as a flag: the 0.16.0 release notes list it, but it was removed before the tag (`19e156e`). The skill says to redirect stdout.
- A counterexample found under the default partial-order reduction can be longer than the shortest, with wrong step names (`notes/spock/reductions/`). The skill says to check it again with `--exact` before reading or reporting it, and to compare state counts only under `--exact`.

## [1.4.0] - 2026-12-08

### Added
- `references/effective-specs-and-proofs.md`, section 2: what to model when the code shows no state (order and concurrency, failures, messages, deploys, product flows), the questions that need no steps (a rule for every input, one rule implying another, two designs that agree), and when not to translate a pure function into spock. "Check a Rule for Every Input" shows a model whose `next` never takes a step and whose `init` gives one state per input, with a bug variant; both models were checked on `main` (`888a5fd`). The later sections are renumbered 3–8, and the file has a contents line.
- `references/trace-validation.md`, "Recording Runs From a Test Suite": one trace file per run; logging what the process sees instead of the model's phase; logging each fact on every line, with a checked example of a hidden step placed too early; counting only steps with a `line` in `--json`, since hidden steps are placed by guess; choosing the grain; a negative control against a bug variant; flushing each line so a SIGKILL keeps it; what to make hidden; and logging from the code. It notes that `coverage.actions` counts hidden steps where spock placed them, and gates a set of runs on `missing_actions`. From a pilot on a three-process command (`notes/statechart/conformance/`, linked from the section), where checking every run made an ordering bug fail 64 tests instead of 2.
- `SKILL.md`: the reference table names both additions.

## [1.3.0] - 2026-12-08

### Changed
- Recalibrated for spock built from upstream `main` at `888a5fd`, which is past the `v0.13.0` release and still calls itself `spock 0.13.0`. Every claim below was checked against that build.
  - `SKILL.md` says which build it needs, how to install it (`cargo install --locked --git https://github.com/leostera/spock spock-cli`), and how the published 0.13.0 release differs.
  - Language: `exists` for "there is" (a Boolean `any` is now an error), flat `any p: P { a(p), b(p) }`, `Nat`, fixed-width integers (`u8` … `i64`), and `use lib/other as o` read from one source root (`--root`).
  - Running checks: `check` and `prove` take paths (default `./spec`) and grade each model's `expect` (exit `0`, `1`, `15` or `150`); `--ignore-expect` gives the raw exits; `--quiet`, `--root` and one `--workers` budget; `spock fmt`, `spock types` and `spock generate`.
  - JSON: `check` and `prove --json` write a line per model, with `expected`, `expectation_matched` and `passed`; `trace_kind` marks a branching or probability trace; fixed-width integers are `{"type": "u8", "value": "255"}`.
  - `references/refinement-and-liveness.md` covers branching (`possibly`, `inevitably`, `within`), past (`once`, `since`, `previously`) and probability (`random`, `almost_surely`) properties, with the models they refuse.
  - `references/proofs-and-symbolic.md` says that `z3` must be on `PATH`, that `spock prove` grades only an `init` failure as an expected bug (never a counterexample to induction), and that SMT refuses fixed-width integers and `random`.
  - `references/trace-validation.md` covers `spock types`, `spock generate`, the runner examples in upstream `integrations/`, and `spock_trace = "0.13"`.
- `references/examples/`: Boolean `any` became `exists` in `ewd840.spock`, `paxos.spock` and `voting.spock`. All `18/18` models still pass, with the same state counts as on 0.11.0.
- `scripts/trace_to_mermaid.py` reads JSON lines of reports and picks one with `--model NAME`. It notes when a branching rule is about the paths from a state (`trace_kind: branching_prefix`) and when a probability rule is about the runs from an initial state (`probability_initial`). It prints fixed-width integers as spock does (`254u8`), and writes the model's `expect` and whether the report meets it as a comment.

### Fixed
- `scripts/trace_to_mermaid.py`: when spock stopped at a broken invariant, step property or deadlock, the note now says `spock stops at the first rule it finds broken, so other rules may break too`. `unchecked` lists only temporal properties, so the other invariants a stopped run didn't check went unmentioned.

### Added
- `tests/fixtures/spock/main/`: real reports from `main` for `check` (branching, past, probability, fixed-width and expected bugs), `prove` (an unreachable and a reachable counterexample to induction), and `check --symbolic`, with the specs that make them.

## [1.2.4] - 2026-12-07

### Fixed
- `scripts/trace_to_mermaid.py` no longer writes charts that Mermaid can't parse. A colon in an arrow's label or a note stops Mermaid 10 and 11, so every deadlock (`deadlock: no enabled action`), every `differs` divergence and every action with a map or struct argument gave a broken chart. The colon is now written as `#58;`, as statechart does since 1.5.7.
- A liveness lasso no longer colors its last state `breaks`, as if that state broke the rule. Every state in the loop gets a dashed border (`repeats`, as in statechart), and the note says `goes back to Init and repeats forever, so it breaks property …`.
- The rules a report lists in `unchecked` are no longer left out: the last state's note adds `this run did not check all of …`.
- `--diff-only` prints only the entries of a map that changed (`status[w1] = Busy(0)`, `m[k] = (removed)`), as spock's text output does, in place of the whole map. A list of pairs whose entries can't replay the change, such as a reordered `Seq<(K, V)>`, still prints whole.

### Added
- `tests/fixtures/spock/`: seven reports from spock 0.11.0 and the spec that makes them, run by `make test-spock`.
- `notes/spock/trace_to_mermaid/diff_only.spock` checks the `--diff-only` rule over every list of up to three pairs, with models for the first draft of the fix and for missing `(removed)` lines; `test_diff_only_lines_rebuild_every_value` checks the script on the same values.

### Changed
- `references/cli-and-json.md` describes the marks, the `unchecked` note, map entries under `--diff-only`, and why a list of pairs always shows as a map.

## [1.2.3] - 2026-12-03

### Changed
- Updated for `spock 0.11.0` (upstream `v0.11.0`, `36478e0`); every claim below was checked against the 0.11.0 binary, and the `references/examples/` corpus still passes `18/18` with the same state counts (`tcommit_unbounded.spock` still proves `38/38`).
- `SKILL.md` and `references/cli-and-json.md` document `spock check --gpu`: safety checked on the GPU (Metal on macOS, CUDA on Linux), CPU fallback with the reason on stderr for models with temporal `properties` or `symmetry`, violations replayed on the CPU for the same shortest behavior, no result cache, and no `--symbolic`.
- `SKILL.md`, `references/trace-validation.md` and `references/cli-and-json.md`: `{}` for a struct that has fields is an error in a trace, like `null` for a field that isn't an `Option`; nested struct fields are covered one by one (`p.a`, `p.b`), and `--require-fields p` needs all of them.
- `references/language-reference.md`: an `Option<Int>` value can go where an `Option<lo..=hi>` is expected, and the range is still checked.
- `spock_trace` version `0.11`, and the `0.10.0` version labels in `references/` now say `0.11.0` (views, `requires`/`ensures`, `where` refinements and `spock export --lean` are still unsupported).
- `references/examples/README.md` says that `tcommit_unbounded.spock` needs `z3` on `PATH`.

## [1.2.2] - 2026-12-03

### Added
- Cross-link in `SKILL.md` under `## When to use spock vs statechart` to `implementation-simplification` for subtractive verification of redundant guards, shadow state, locks, or premature abstractions.

## [1.2.1] - 2026-12-02

### Added
- Cross-link in `SKILL.md` under `## When to use spock vs statechart` to `abstraction-discovery` for designing, proving, and enforcing deeper abstractions while deleting displaced code.

## [1.2.0] - 2026-12-02

### Added
- `references/examples/` runnable `.spock` reference corpus (`11` specs, `18/18` models verified with `spock test --no-cache`, including `tcommit_unbounded.spock` proving `38/38` obligations via `spock prove`), indexed in `references/examples/README.md` and linked from `SKILL.md` and `references/effective-specs-and-proofs.md`.

## [1.1.2] - 2026-12-02

### Added
- `references/language-guide.md`: RFD0001 `#guide-level-explanation` language walkthrough (`lost_update.spock`), full Spock ↔ TLA+ operator table, action/property/fairness examples, and `model` overview linked from `SKILL.md` and `references/language-reference.md`.

### Fixed
- **Machine-integer vs mathematical `Int` guidance** (`references/proofs-and-symbolic.md`, `references/effective-specs-and-proofs.md`, `references/language-reference.md`, `SKILL.md`): clarified that `--symbolic` and `spock prove` use mathematical unbounded integers rather than machine integers, with explicit `.spock` helper patterns for checked bounds, linear modular wrapping, and saturating arithmetic.
- **4-outcome CTI triage semantics** (`references/proofs-and-symbolic.md`, `references/effective-specs-and-proofs.md`, `SKILL.md`): distinguished reachable safety bugs, reachable false `inductive` helpers, bounded `--triage-depth N` unresolved reachability, and genuinely unreachable CTIs; also fixed `references/trace-validation.md` on first-line `init` requirements.
- **Partial runtime observations in `scripts/trace_to_mermaid.py`** (`references/cli-and-json.md`): separated `complete_model`, `reconstructed_behavior`, and `partial_observation` modes so omitted fields in partial traces are never labeled `(removed)` under `--diff-only`, cumulative last-observed values are tracked across steps, and action-only lines (`{"action": "increment"}`) preserve transition labels with `(unobserved)` state.

## [1.1.1] - 2026-12-02

### Fixed
- Hardened `scripts/trace_to_mermaid.py` after `statechart` (`everystate`) and `spock` (`test`, `prove`, `--symbolic`, `trace`) formal verification + live replays:
  - Catch `UnicodeDecodeError`, output `--out` write `OSError`, malformed `outcome`/`failures`/`witness`/`misses`, and `BrokenPipeError` cleanly without unhandled tracebacks.
  - Reject `bool` (`True`/`False`) masquerading as `int` for `back_to` / `line`, reject `spock test --json` summaries cleanly, and distinguish 1-line NDJSON objects containing report key names (`obligations`, `behavior`, `outcome`).
  - Use type-aware equality in `--diff-only` so `0` ↔ `False` and `1` ↔ `True` transitions are not dropped as `(unchanged)`.

## [1.1.0] - 2026-12-02

### Added
- `references/` guide suite (`effective-specs-and-proofs.md`, `language-reference.md`, `cli-and-json.md`, `proofs-and-symbolic.md`, `trace-validation.md`, `refinement-and-liveness.md`) distilled from `leostera/spock` RFDs, `--help`, and `spock_trace` crate sources, plus a `## References` index table in `SKILL.md`.
- Curated links to `leostera/spock/specs` and `tlaplus/Examples` as a side-by-side porting reference in `references/effective-specs-and-proofs.md`, plus an explicit note on `spock`'s single-trace/no-Mermaid-graph output boundary in `SKILL.md`.
- `scripts/trace_to_mermaid.py` (with offline tests in `tests/test_spock_trace_to_mermaid.py` and `make test-spock`) to convert a single `spock check`/`prove`/`trace` `--json` report or raw `.jsonl` trace into a Mermaid `stateDiagram-v2`.

## [1.0.0] - 2026-12-02

### Added
- Initial addition of the `spock` companion plugin adapted from [leostera/spock](https://github.com/leostera/spock) (`crates/spock/SKILL.md`, MIT `LICENSE` at plugin root, commit `afda2d8`).
- Documents writing, explicit-state and bounded symbolic checking (`spock check`, `--symbolic --depth N`), unbounded inductive proofs (`spock prove`), `expect`-driven suites (`spock test`), and JSONL / Rust runtime trace checking (`spock trace`, `spock_trace`).
- Adds `## When to use spock vs statechart` to route Mermaid statechart + TLA+ diagrams to `statechart` and interactive HTML explainers to `code-walkthrough`.
