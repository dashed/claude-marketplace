# Spock CLI, Exit Codes, Caching, & JSON Schemas

Verified against `spock 0.11.0` (`crates/spock/src/{main,prove,test_cmd,trace,json}.rs`).

## Commands & Options

### `spock` / `spock test [PATHS...]`
Bare `spock` defaults to `spock test .` (recursively finding `.spock` files, skipping `.git`/dotfiles, `target`, `node_modules`, `dist`). Automatically dispatches models with unbound `type T;` or `const N: Ty;` to `spock prove`.

| Flag | Default / Purpose |
|---|---|
| `--filter <SUBSTR>` | Run only models whose `"<file> <model>"` contains `<SUBSTR>` |
| `--workers <N>` | Bound parallel model checks (`>= 1`; default: cores) |
| `--max-distinct <N>` | Stop any explicit-state model with error after `N` distinct states |
| `--json` | Emit summary + per-model JSON report |
| `--no-cache` | Bypass read/write cache |
| `--cache-dir <DIR>` | Override cache directory (default: `$SPOCK_CACHE_DIR`, else OS user cache dir) |

### `spock check [OPTIONS] <SPEC>`

| Flag | Default / Purpose |
|---|---|
| `--model <NAME>` | Model to check (optional if file declares 1 model) |
| `--workers <N>` | Worker threads (default: one per core) |
| `--max-distinct <N>` | Abort with error once `N` distinct states are stored |
| `--ir` | Print lowered `spock_ir::Program` and exit `0` |
| `--gpu` | Check safety on the GPU (RFD0010: Metal on macOS, CUDA on Linux). stderr says `spock: checked on Metal GPU (...)`, or why the model is ineligible (temporal `properties`, `symmetry`, ...) before it is checked on the CPU. A violation is replayed on the CPU for the same shortest behavior. Never answers from the cache; conflicts with `--symbolic` (exit `2`) |
| `--json` | Emit single JSON report object |
| `--no-cache` / `--cache-dir <DIR>` | Control result cache (`check` explicit mode only) |
| `--symbolic` | Run bounded SMT checking (`RFD0009`) instead of compiled explicit search |
| `--depth <N>` | Step depth for `--symbolic` (default `10`) |
| `--solver <z3\|cvc5>` | SMT solver for `--symbolic` (default `z3`) |
| `--timeout <SECS>` | Per-query solver timeout for `--symbolic` (default `30`) |
| `--dump-smt` | Print SMT-LIB2 transcript when running `--symbolic` |

### `spock prove [OPTIONS] <SPEC>`

| Flag | Default / Purpose |
|---|---|
| `--model <NAME>` | Model to prove (allows unbound `type T;` and `const N: Ty;`) |
| `--solver <z3\|cvc5>` | SMT solver backend (default `z3`) |
| `--timeout <SECS>` | Per-obligation timeout (default `10`) |
| `--workers <N>` | Parallel solver obligations (default: cores) |
| `--no-vacuity` | Skip checking satisfiability of `assumptions` |
| `--dump-smt` | Print SMT-LIB2 transcript on failed or `unknown` obligations |
| `--no-cache` / `--cache-dir <DIR>` | Disable or relocate proof cache |
| `--triage-depth <N>` | Bounded reachability triage depth for CTI pre-states (`0` disables; default `6`) |
| `--json` | Emit proof report JSON including CTIs and triage reachability |

### `spock trace [OPTIONS] <SPEC> <TRACE>`
`<TRACE>` is an NDJSON file, human trace text formatted as `spock check` prints, or `-` for stdin.

| Flag | Default / Purpose |
|---|---|
| `--model <NAME>` | Model to validate against |
| `--max-states <N>` | Abort if nondeterministic frontier exceeds `N` candidate states (default `1_000_000`) |
| `--require-all-actions` | Exit `16` unless every leaf action reachable from `next` fired |
| `--require-actions <ACTION>` | Require specific actions (`foo` or `State::foo`; comma-separated or repeatable) |
| `--require-all-fields` | Exit `16` unless every `State` field path was observed in `trace`; a nested struct's fields are separate paths (`p.a`, `p.b`) |
| `--require-fields <FIELD>` | Require specific `State` fields (comma-separated or repeatable): `p.a` needs that path, and a struct field `p` needs every `p.*` path |
| `--max-stutters <N>` | Exit `16` if pure-stutter steps exceed `N` |
| `--json` | Emit structured JSON report (`behavior`, `misses`, `coverage`) |

### `spock skill`
Prints the bundled upstream `SKILL.md` to stdout.

## Caching & Environment Variables

- **`SPOCK_CACHE_DIR`**: Overrides the default cache location (`--no-cache` bypasses reading & writing; use `--no-cache` when benchmarking). Cache keys incorporate the spec, transitive `use` files, model, options, and compiler build. `spock check --gpu` neither reads nor writes the cache.
- **`SPOCK_TRACE_DIR`**: Directory where `spock_trace::Trace::for_test(name)` automatically writes `<name>.jsonl` traces during `cargo test`.
- **`NO_COLOR`**: Disables ANSI color output when set.

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | Passed (`check`, `prove` all obligations proved, `trace` matched, `test` all matched `expect`) |
| `1` | `spock test`: at least one model failed its `expect` |
| `2` | Invalid CLI arguments |
| `10` | `ASSUME` / `assumptions` false (or contradictory assumptions under `spock prove`) |
| `11` | Deadlock detected |
| `12` | Invariant, inductive obligation, or declared range type violated |
| `13` | Step property or temporal/liveness property violated |
| `14` | `spock trace`: no behavior matches the trace |
| `15` | `spock prove` or `--symbolic`: solver returned `unknown` or timed out |
| `16` | `spock trace`: behavior conformed, but failed a `--require-*` / `--max-stutters` coverage gate |
| `150` | Parse/type/trace error or runtime spec evaluation error (overflow, missing key, etc.) |

## `--json` Output Schemas & Value Encoding

All JSON reports set `"version": 1`, `"spec"`, `"model"`, `"outcome": { "kind": ..., ... }`, `"seconds"`, and (when applicable) `"unchecked": [...]`. Pretty-printed when stdout is a TTY; compact single-line when piped.

### Value Encoding
- `Bool` / `Int`: JSON boolean / integer.
- Atoms & fieldless enum constructors: JSON string (`"w1"`, `"Idle"`).
- Constructors with positional payload: `{ "Busy": 0 }` (single) or `{ "Pair": [a, b] }` (multiple).
- Constructors with named fields: `{ "PreparedMsg": { "rm": "r1" } }`.
- Structs: JSON object in declaration order.
- Sets / Sequences / Tuples: JSON arrays.
- Maps: array of `[key, value]` 2-element arrays.

### Key Top-Level Fields by Mode
- **`spock check --json`**: `outcome.kind` in `ok | assumption | invariant | step_property | property | deadlock | error` (`location: { file, line, column }`); `distinct`, `generated`, `depth`, `trace: [{ action, args, state }]`, plus optional `back_to` (0-based loop index in `trace`) and `back_step: { action, args }` for looping temporal lassos.
- **`spock check --symbolic --json`**: `mode: "symbolic"`, `depth_checked`, `outcome.kind` in `ok | assumption | invariant | step_property | unknown | error`, `trace`.
- **`spock prove --json`**: `outcome.kind` in `proved | failed | unknown | error`; counts `obligations`, `proved`, `failed`, `unknown`; `failures[]` (`kind`, `label`, `action`, `target`, `pre`, `post`, optional `reachability: { kind: "reachable", steps, witness } | { kind: "unreachable", depth }`); `unknowns[]` (`kind`, `label`, `reason`).
- **`spock trace --json`**: `outcome.kind` in `matches | coverage | invariant | step_property | diverges | error`; `states`, `matched`, `most`, `generated`, `behavior: [{ line, action, args, state }]`; on `diverges`, `misses[]` with `from` and `why` (`not_enabled`, `arguments`, or `differs` listing `{ path, seen, spec }`); plus `"coverage": { actions, leaf_actions, missing_actions, observed_fields, spec_fields, missing_fields, stutters }`.
- **`spock test --json`**: `{ version: 1, passed, failed, seconds, results: [{ spec, model, passed, expected?, actual, distinct, generated, depth, obligations?, proved?, seconds, cached }] }`.

## Rendering Single Traces as Mermaid (`scripts/trace_to_mermaid.py`)

`spock` does not emit full reachable state graphs, so full-graph statecharts remain `statechart`'s job. To visualize a single failing path, CTI, or trace run as Mermaid `stateDiagram-v2`, pipe `--json` or `.jsonl` into [`../scripts/trace_to_mermaid.py`](../scripts/trace_to_mermaid.py):

```console
$ spock check --json spec.spock > out.json || python3 scripts/trace_to_mermaid.py out.json --diff-only
$ spock check --symbolic --json spec.spock > sym.json || python3 scripts/trace_to_mermaid.py sym.json
$ spock prove --json spec.spock > prove.json || python3 scripts/trace_to_mermaid.py prove.json --failure-index 0
$ spock trace --json spec.spock run.jsonl > trace.json || python3 scripts/trace_to_mermaid.py trace.json
$ python3 scripts/trace_to_mermaid.py run.jsonl --fields pc,rm --direction LR -o trace.mmd
```

- Renders three input classes with distinct omitted-field semantics:
  - **Complete model states** (`spock check --json`, `--symbolic --json`, `spock prove --json`): draws `[*]` for reachable traces/witnesses and omits `[*]` for unreached CTIs.
  - **Reconstructed conforming behaviors** (`spock trace --json`): renders complete reconstructed `behavior` steps (including `L{line}` / `hidden` tags and `Diverge` misses).
  - **Partial runtime observations** (raw `.jsonl` / NDJSON arrays): preserves action-only lines (`{"action":"increment"}`) as `(unobserved)` states with labeled edges, tracks cumulative last-observed values under `--diff-only`, and never mislabels omitted fields as `(removed)`.
- Options: `--diff-only` (show only changed fields relative to previous state or last observed value), `--fields f1,f2`, `--failure-index N` (`prove` failures), `--direction TB|LR`, `--title TEXT`, and `-o FILE`.
