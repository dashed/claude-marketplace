# Changelog - spock

All notable changes to the spock skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.4.0] - 2026-12-08

### Added
- `references/effective-specs-and-proofs.md`, section 2: what to model when the code shows no state (order and concurrency, failures, messages, deploys, product flows), the questions that need no steps (a rule for every input, one rule implying another, two designs that agree), and when not to translate a pure function into spock. "Check a Rule for Every Input" shows a model whose `next` never takes a step and whose `init` gives one state per input, with a bug variant; both models were checked on `main` (`888a5fd`). The later sections are renumbered 3–8, and the file has a contents line.
- `references/trace-validation.md`, "Recording Runs From a Test Suite": one trace file per run; logging what the process sees instead of the model's phase; logging each fact on every line, with a checked example of a hidden step placed too early; counting only steps with a `line` in `--json`, since hidden steps are placed by guess; choosing the grain; a negative control against a bug variant; flushing each line so a SIGKILL keeps it; what to make hidden; and logging from the code. It notes that `coverage.actions` counts hidden steps where spock placed them, and gates a set of runs on `missing_actions`. From a pilot on a three-process command (`notes/statechart/conformance/`, linked from the section), where checking every run made an ordering bug fail 62 tests instead of 1.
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
