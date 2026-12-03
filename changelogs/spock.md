# Changelog - spock

All notable changes to the spock skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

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
