# Changelog - spock

All notable changes to the spock skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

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
