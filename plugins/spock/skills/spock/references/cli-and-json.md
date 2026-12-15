# Spock CLI, Exit Codes, Caching, & JSON Schemas

Checked against spock 0.18.0, built from the `v0.18.0` tag, by running each command and
reading `crates/spock/src/main.rs`, `suite/`, `trace.rs`, `lint_cmd.rs`, `migrate_cmd.rs`,
`daemon_cmd.rs`, `mcp_cmd.rs`, `x_cmd.rs`, `config.rs`, `crates/spock_engine/src/memory.rs`
and `crates/spock_report/src/json.rs`. What changed since 0.13.0 is in "Install" in
[`../SKILL.md`](../SKILL.md).

The text output is for people: a line per model ending in `🖖`, a Spock quote after a
counterexample, and a summary. Tools should read `--json`.

Contents: commands · `check` and `prove` · reductions · memory limits · `test` · `trace` ·
`lint` · `migrate` · `fmt` · `daemon` and `mcp` · `x` · `init` and `spock.toml` · `lsp` ·
removed in 0.18 · caching and environment · exit codes · JSON

## Commands

`spock --help` lists 12 commands. Two more are hidden.

| Command | Does |
|---|---|
| `spock [PATHS..]` | `spock check` with the same arguments |
| `spock check [PATHS..]` | checks every selected model and grades it against its `expect` |
| `spock prove [PATHS..]` | proves every selected model by induction, then grades its `expect` |
| `spock test [PATHS..]` | runs `test name { .. }` blocks against real code; see [`testing-real-code.md`](testing-real-code.md) |
| `spock trace SPEC TRACE`, `spock trace gen SPEC` | checks a run's log against a model; writes valid traces from a model |
| `spock lint [PATHS..]` | finds dead actions, redundant guards, dead arms and symmetry issues |
| `spock migrate FILE.tla [FILE.cfg]`, `spock migrate FILE.qnt` | translates a TLA+ or Quint spec to `.spock` |
| `spock fmt [--check] [PATHS..]` | formats specs |
| `spock daemon start\|stop\|status\|watch\|serve` | a background process that keeps compiled models warm |
| `spock mcp` | a Model Context Protocol server on stdio, with 16 tools |
| `spock init [DIR]`, `spock lsp`, `spock skill` | writes `spock.toml`; serves editors; prints upstream's `SKILL.md` |
| `spock x ir\|types\|dump-smt\|memory\|dst-wasm` | hidden: tools for diagnosis |
| `spock cloud ..` | hidden and experimental: a remote `spock cloud` service; not covered here |

`check`, `prove`, `test`, `lint` and `fmt` select `./spec` by default, recursively. Without
it they exit `150` and say `We looked for specs in ./spec but could not find any.`

## Suite commands: `spock`, `spock check`, `spock prove`

Both take the same selection and grading options. Bare `spock` is `spock check`.

| Option | Default / Purpose |
|---|---|
| `[PATHS...]` | `.spock` files or directories, searched recursively (default `./spec`; a missing directory or an empty selection exits `150`). A file with several models runs them all. A file with no model is a library: skipped in a directory, an error when named |
| `--model <NAME>` | Run only models with exactly this name, in every selected file |
| `--filter <SUBSTR>` | Run only models whose `"<file> <model>"` contains `<SUBSTR>` |
| `--workers <N>` | One worker budget for the whole run, not per model (default `$SPOCK_WORKERS`, else one per core; a `SPOCK_WORKERS` that isn't a positive integer exits `150`) |
| `--quiet` | Print a dot per model (`E` for a failure), then only the unexpected results and a summary. Grading is the same. Conflicts with `--json` |
| `--json` | One JSON line per model on stdout, and only JSON lines on stderr (below) |
| `--no-cache` / `--cache-dir <DIR>` | Skip the result cache, or keep it in `DIR` (default `$SPOCK_CACHE_DIR`, else the OS user cache dir) |
| `--root <DIR>` | Read every `use` from `DIR`; without paths, also select `DIR`. Otherwise the root is the nearest directory named `spec` above the entry file, else the entry's directory |

Without `--quiet`, `check` prints each model's full report, expected counterexamples too,
then a line per model (`ok    jobs.spock three_workers (ok)`, or `FAIL ...` with what it
expected and got), then `2 models: 2 passed, 0 failed`.

### `spock check` options

| Flag | Default / Purpose |
|---|---|
| `--max-distinct <N>` | Stop a model with an error after `N` distinct states (exit `150`; the result is cached) |
| `--max-memory <SIZE>` | Stop a model with `Out of available memory` when the process uses more than `SIZE`: `16G`, `4096M`, `512MiB`, a byte count, or `1%` to `99%` of RAM (below) |
| `--gpu` | Check safety on the GPU (RFD0010: Metal on macOS, CUDA on Linux). stderr says so (`spock: checked on Metal GPU (..)`), or says why a model is ineligible before checking it on the CPU. A violation is replayed on the CPU for the same shortest behavior. Never answers from the cache. Conflicts with `--symbolic` and `--no-gpu` (exit `2`) |
| `--no-gpu` | Check on the CPU even when `spock.toml` asks for the GPU |
| `--exact` | Turn off both reductions (below): every state, as TLC counts them. Conflicts with `--symbolic` |
| `--symbolic` | Bounded SMT checking (RFD0009) instead of explicit search. Without it, a model with unbound types or constants is sent to `spock prove` |
| `--depth <N>` | Step depth for `--symbolic` (default `10`) |
| `--solver <z3\|cvc5>` | SMT solver for `--symbolic` (default `z3`, which must be on `PATH`) |
| `--timeout <SECS>` | Per-query solver timeout for `--symbolic` (default `30`) |
| `--config <FILE>` / `--no-config` | Read defaults from `FILE`, or ignore `spock.toml`. Only `check` (and bare `spock`) takes them |

Hidden flags, accepted but not in `--help`:

| Flag | Does |
|---|---|
| `--ignore-expect` | `check` and `prove`: pass or fail on the raw outcome, not on `expect`, and exit with the raw codes below |
| `--no-coi`, `--no-por` | `check`: turn off one reduction. `--exact` turns off both |
| `--dump-smt` | `check --symbolic`: print every query's SMT-LIB2; `prove`: only the failed or `unknown` obligations'. `spock x dump-smt` does the same |

`--coi`, `--por`, `--reduce` and `--ir` were removed in 0.18 (exit `2`); the IR is
`spock x ir`.

### The reductions

For invariants, step properties and deadlock, the default search leaves out fields that
can't change a verdict (cone of influence, COI) and orders of independent steps
(partial-order reduction, POR), so a model can reach many times fewer states than with
`--exact` on specs with bookkeeping fields or independent components. A field that only
records (a last-action tag, a tally no guard reads) is left out; one a guard reads stays. A
left-out field whose type has a range is still checked against it. The verdict is the same,
and a counterexample is replayed on the full state so every field prints. An unread `#ghost`
field is left out too (since 0.17), on liveness and fairness models as well, unless
computing it could stop the check.

- **Counterexamples are shortest again in 0.18.** When a search under POR ends in anything
  but `ok`, spock searches again without POR. So the trace is a shortest one, with the right
  step names, and the counts are those of the search without POR. In 0.16.0 and 0.17.0 a
  trace could be longer than the shortest, with wrong step names
  ([leostera/spock#58](https://github.com/leostera/spock/issues/58)). The reproduction in
  the marketplace's `notes/spock/reductions/` (two independent counters, `a < 2` broken)
  printed 6 states, all named `inc_a`, with 0.17.0, and prints the 3-state behavior
  `init`, `inc_a`, `inc_a` with 0.18.0, with and without `--exact`.
- **Compare state counts only under `--exact`**, with TLC, with an older spock or in a test.
  A passing model still reports reduced counts: two independent counters `0..=4` gave 9
  distinct states by default, 25 with `--no-por` and 41 with `--exact`. On the GPU, the
  same model gave 25: COI, but no POR.

### Memory limits

Explicit search (CPU and GPU) and `spock daemon` keep some of the host's RAM free: 10% of
it, at least 512 MiB and at most 4 GiB (and at most half the RAM). `spock x memory` prints
the host's total and available RAM, this reserve and the process's size. `--max-memory SIZE`
(or `$SPOCK_MAX_MEMORY`) adds a limit on the process. When either is hit, the model stops
with an error:

```text
error: Out of available memory
grows: 524,287 distinct states, depth 262144 (1,048,571 generated in 1.84 s)
FAIL  grow.spock grows: expected ok, got error: Out of available memory
```

That run had `--max-memory 64M` on a model whose state grows forever. It exits `150`, and
the result isn't cached: the next run searches again. A bad `--max-memory` exits `150`
(`invalid --max-memory: unknown memory unit ..`); a bad `$SPOCK_MAX_MEMORY` is ignored.
`spock prove` and `--symbolic` don't take `--max-memory`: the solver runs outside these
checks. `--max-distinct` stays the way to bound a search by states.

### `spock prove` options

| Flag | Default / Purpose |
|---|---|
| `--solver <z3\|cvc5>` | SMT solver (default `z3`, which must be on `PATH`) |
| `--timeout <SECS>` | Per-obligation timeout (default `10`) |
| `--no-vacuity` | Skip checking that `assumptions` can all hold |
| `--triage-depth <N>` | Search up to `N` steps from `init` for each CTI pre-state (`0` disables; default `6`) |

`prove` prints its progress on stderr (`proving spec.spock unbounded: preparing`, phases and
obligation counts, never a state count). `--quiet` and `--json` turn it off. It doesn't
take `--config`, `--max-distinct` or `--max-memory` (exit `2`). Details are in
[`proofs-and-symbolic.md`](proofs-and-symbolic.md).

## `spock test [PATHS...]`

Runs the `test name { .. }` blocks in the selected files against real code: a WASI program
under spock's deterministic host (`mode = dst`) or a driver on stdin and stdout
(`mode = drive`). It doesn't check models. On files with no `test` block it prints
`spock test: no matching `test` blocks found` and exits `0`, so a script that still runs
`spock test` to check specs passes without checking anything: use `spock check`. Its flags
(`--test`, `--filter`, `--runtime`, `--mode`, `--seed`, `--seeds`, `--steps`, `--list`,
`--json`, `--entry-bin`, `--runtime-cmd`, `--root`) and the block's settings are in
[`testing-real-code.md`](testing-real-code.md).

## `spock trace`

`spock trace SPEC TRACE` and `spock trace check SPEC TRACE` are the same command. `TRACE`
is an NDJSON file, a behavior as `spock check` prints one, or `-` for stdin. It never reads
`expect` and has no `--no-cache` (exit `2`). The trace format and the recording advice are
in [`trace-validation.md`](trace-validation.md).

| Flag | Default / Purpose |
|---|---|
| `--model <NAME>` | Model to check against (optional if the file has one model) |
| `--root <DIR>` | Read every `use` from `DIR` |
| `--max-states <N>` | Stop with an error if the run could be in more than `N` states at one line (default `1_000_000`) |
| `--require-all-actions` | Exit `16` unless every leaf action reachable from `next` fired |
| `--require-actions <ACTION>` | Require specific actions (`foo` or `State::foo`; comma-separated or repeatable) |
| `--require-all-fields` | Exit `16` unless every `State` field path was observed; a nested struct's fields are separate paths (`p.a`, `p.b`) |
| `--require-fields <FIELD>` | Require specific `State` fields: `p.a` needs that path, and a struct field `p` needs every `p.*` path |
| `--max-stutters <N>` | Exit `16` if pure-stutter steps exceed `N` |
| `--daemon` / `--no-daemon` / `--socket <PATH>` | Use `spock daemon`, starting it if needed; never use it. Without either, a running daemon is used and spock falls back to checking locally if the call fails |
| `--json` | One JSON object (below) |

`spock trace gen SPEC` writes traces that the model allows, as NDJSON:
`--strategy coverage|random|bfs` (default `coverage`, which reaches for actions not yet
taken), `--count` (default `1`), `--steps` (most steps per trace, default `25`), `--seed`
(default `1`), `--max-states` (for `bfs`, default `100000`), `--include-ghost`, `--out PATH`
(a file for one trace, else a directory of `trace-001.ndjson`, ..), the same daemon flags,
and `--json`. One trace on stdout is bare NDJSON, which `spock trace` and
`scripts/trace_to_mermaid.py` read; its first line is `{"action":"State::init",..}`. With
`--count` above 1 or with `--out`, the text output starts with a line such as
`generated 2 trace(s) for tcommit.spock [three_rms] (strategy=coverage, seed=1, actions=2/3, states=10, 4.3ms)`,
and on stdout a `--- trace 1 (4 events) ---` line comes before each trace.
These are the model's states, not the code's: use them to choose inputs, then check what
the code does with `spock trace`.

## `spock lint [PATHS...]`

Looks for spec bugs that `check` passes. Each finding has a code, a severity, a fix and a
way to verify the fix:

| Code | Severity | Finds |
|---|---|---|
| `dead-action` | warning | an action of `next` that no reachable state takes |
| `dead-arm` | warning | an arm of an `if` or `match` in `next` that no reachable state takes, in any model of the file |
| `redundant-guard` | note | a `require` that never alone refuses its action, and whose removal leaves the answer, states and steps the same in every model of the file |
| `symmetry-undeclared` | note | an atom type a `symmetry` could permute; `--measure N` checks the model with and without it, each stopped at `N` states |
| `symmetry-inert` | note | a type in `symmetry` with fewer than two atoms in this model |
| `symmetry-choose` | warning | a `choose` that may break the model's symmetry |
| `coverage-unavailable`, `coverage-incomplete` | note | the search couldn't run, or stopped at `--max-distinct` (default `1_000_000`) before every state, so the three searches above prove nothing |

`--no-search` keeps only the static findings (the three symmetry codes); `--model`,
`--filter`, `--root`, `-q` (only models with findings) and `-v` (every finding's `verify`
and `breaks`) work as for `check`. `lint` exits `0` even with warnings, and `150` when a
selected spec doesn't load. It does not look for vacuous invariants, shadowed names or
fields that grow forever, though the 0.18 release notes say so: mutate the spec to check an
invariant (the `spock` skill's "Make sure the check can fail").

`spock generate` was removed in 0.18. Nothing lists each guard and field write with a path
to it any more: `spock lint` reports the actions, guards and arms that no reachable state
reaches, `spock trace gen --strategy coverage` writes traces that take the actions
(`covered_actions` of `total_leaf_actions` in its `--json`), and `spock test` with
`mode = drive` steers a driver toward new states.

## `spock migrate <TLA> [CFG]`

Translates a TLA+ spec (`.tla`, with its `.cfg`; the default is the `.cfg` next to it) or a
Quint spec (`.qnt`, parsed by spock itself) into `.spock`. It infers types, turns primed
formulas and `UNCHANGED` into `Self { ..self, .. }`, and prints the optimizations it made.
Options: `-o FILE` (else stdout), `--model NAME`, `--no-opt` (a 1:1 translation),
`--keep-typeok` (keep `TypeOK` in `invariants` even when the field types enforce it) and
`--json` (`{code, diagnostics, formatted, optimizations, typecheck_errors}`). It exits `0`,
or `1` when the input doesn't parse or the output doesn't type-check.

A 15-line TLA+ counter with `CONSTANT N = 3`, `INVARIANT TypeOK` and `CHECK_DEADLOCK FALSE`
became a spec with `x: 0..=N`, `deadlock = false;` and `TypeOK` left out ("enforced
statically by State field types"); `spock check --exact` gave 5 distinct states, as TLC
counts them. Check every migrated spec with `--exact`, as `migrate` says. A Quint file has
no `.cfg`: the model it writes lists no `invariants` and checks deadlock, so add both.

## `spock fmt [--check] [PATHS...]`

Formats `.spock` files and directories (default `./spec`, libraries too), or stdin to stdout
with `-` (no imports loaded, no model checked). Four spaces, a 100-column target, LF. It
keeps comments, literal spellings, parentheses and item order, puts each variant of a type
on its own line, and flattens `any p: P { any { a(p), b(p) } }` to `any p: P { a(p), b(p) }`.
`--check` writes nothing and exits `1` when a file needs formatting. Invalid syntax in any
selected file stops every write (exit `150`); a read-only file or a symlink is not written.

## `spock daemon` and `spock mcp`

`spock daemon` replaces the `spockd` binary of the 0.17 `main` branch. One process per user
keeps compiled models in memory, compiles watched specs again when they are saved, and has
the memory reserve above. Its socket is `$SPOCK_DAEMON_SOCKET`, else
`$XDG_RUNTIME_DIR/spockd.sock`, else `<temp dir>/spockd-<uid>.sock`, or `--socket PATH`; a
Unix socket path must be short (about 100 bytes on macOS).

| Subcommand | Does |
|---|---|
| `start [--watch PATH]` | starts it in the background; does nothing if it runs |
| `status` | its version, pid, socket, requests, cached models, watched paths and recent violations; exits `1` when it isn't running |
| `watch PATH` | compiles the models in a file or directory now, and again on save |
| `stop` | stops it |
| `serve [--stdio] [--idle-secs N] [--watch PATH] [--max-memory SIZE]` | runs it in the foreground, on the socket or as JSON-RPC on stdin and stdout |

`spock trace` and `spock trace gen` use it, and `spock mcp` sends its tool calls to it;
`check`, `prove` and `lint` on the command line don't.

`spock mcp` serves MCP on stdio for an agent. `--root DIR` (default: the current
directory) limits the files it reads, `--allow-any-path` removes that limit, and `--socket`
picks the daemon. Its 16 tools: `spock_check`, `spock_prove`, `spock_lint`, `spock_fmt`
(a dry run unless `write: true`), `spock_trace_check`, `spock_trace_gen`, `spock_test_list`,
`spock_daemon_status`, `spock_watch`, `spock_violations`, and six for a live session that
steps a model one action at a time: `spock_session_open`, `spock_session_steps` (the
enabled actions), `spock_session_choose`, `spock_session_push` (check one observed event),
`spock_session_finish` (with coverage gates) and `spock_session_list`. There is no tool for
`migrate` or for running `test` blocks. Listing the tools doesn't start the daemon.

## `spock x`

Hidden tools for diagnosis:

| Subcommand | Does |
|---|---|
| `spock x types [--model NAME] [--root DIR] SPEC` | TypeScript declarations for the model's JSON trace lines (was `spock types`; [`trace-validation.md`](trace-validation.md)) |
| `spock x ir [PATHS..] [--symbolic]` | the lowered IR of the selected models (was `spock check --ir`) |
| `spock x dump-smt [PATHS..] [--symbolic --depth N] [--solver] [--timeout]` | runs `prove` and prints the SMT-LIB2 of the failed or `unknown` obligations, so nothing for a model that proves; with `--symbolic`, every query. Exits as they grade |
| `spock x memory [--json]` | host RAM, available RAM, the reserve, `$SPOCK_MAX_MEMORY` and the process size |
| `spock x dst-wasm ARGS..` | the deterministic WASI host that `spock test` uses for `runtime = wasm` |

`spock x types` writes `InitEvent`, `StepEvent`, `TraceEvent`, `ActionArgs`, and a type for
each spec type. A `Rational` field is `number | string`, and a ghost field is keyed
`"#name"`, optional in an observation like every field.

## `spock init [DIR]` and `spock.toml`

Writes a commented `spock.toml` in `DIR` (default `.`, made if needed), and never replaces
one (exit `150`, `File exists`). It doesn't make `./spec`. Bare `spock` and `spock check`
read the nearest `spock.toml`, up to the Git root; no other command does. Its only settings
are still these:

```toml
[check]
max_distinct = 1_000_000   # stop with an error (not a proof) after this many states
gpu = true                 # try the GPU, falling back to the CPU
```

A flag on the command line wins over the file, field by field. An unknown key (such as
`max_memory`), bad TOML or an unreadable file exits `150` before checking. It doesn't move
`./spec` or the `use` root.

## `spock lsp` and `spock skill`

`spock lsp` is a language server on stdin and stdout, for editors: the compiler's
diagnostics, the static lints (the symmetry codes above), hover, inlay types, formatting,
symbols and go to definition, unsaved imported buffers included. It never checks or proves
a model. Neovim and VS Code integrations are in upstream `editors/`. `spock skill` prints
the upstream `SKILL.md` that the binary was built with.

## Removed in 0.18

| 0.17 | 0.18 |
|---|---|
| `spock types SPEC` | `spock x types SPEC` |
| `spock generate SPEC` | removed; see `spock lint` above |
| `spock check --ir` | `spock x ir` |
| `--coi`, `--por`, `--reduce` | removed (exit `2`); `--no-coi`, `--no-por`, `--ignore-expect`, `--dump-smt` are hidden |
| `spock test` exits `2` | `spock test` runs `test` blocks, and exits `0` when there are none |

An old command name is now read as a path by bare `spock`: `spock types f.spock` and
`spock generate f.spock` exit `150` with `types: no such file or directory`, not `2`.

## Caching & Environment Variables

- **`SPOCK_CACHE_DIR`**: Overrides the default cache location (`--no-cache` bypasses reading & writing; use `--no-cache` when benchmarking). Cache keys incorporate the spec, transitive `use` files, model, options, and compiler build. A run stopped by `--max-distinct` is cached; one stopped by the memory limits is not. `spock check --gpu` neither reads nor writes the cache, and `spock trace` has no cache.
- **`SPOCK_NO_CACHE`**: `1`, `true` or `yes` skips the cache of SMT proof obligations.
- **`SPOCK_WORKERS`**: The worker budget when `--workers` isn't given. An invalid value is an error.
- **`SPOCK_MAX_MEMORY`**: A memory limit, as `--max-memory`; the flag wins.
- **`SPOCK_DAEMON_SOCKET`**: The daemon's socket path.
- **`SPOCK_TRACE_DIR`**: Directory where `spock_trace::Trace::for_test(name)` automatically writes `<name>.jsonl` traces during `cargo test`.
- **`SPOCK_VM`**: Any value but empty or `0` runs the engine's VM loop instead of machine code.
- **`NO_COLOR`**: Disables ANSI color output when set.

## Exit Codes

`check` and `prove` grade each model against its `expect` by default:

| Code | `check` / `prove` (graded) |
|---|---|
| `0` | Every model gave what its `expect` says, even a counterexample |
| `1` | A model gave another answer |
| `15` | An answer was incomplete: a solver `unknown`, a rule left in `unchecked`, or nothing to prove |
| `150` | An error in a spec, in the selection, in `spock.toml`, or in the checker; a `--max-distinct` or memory stop |

Unknown, unchecked, empty proof scope and errors never meet an `expect`. `spock prove` grades
only a failure of `init` as an expected violation: a counterexample to induction stays
incomplete, even when triage reaches it.

With the hidden `--ignore-expect`, `check` and `prove` exit with the raw outcome, as 0.13.0
did:

| Code | Meaning |
|---|---|
| `0` | Passed (`check` ok, `prove` all obligations proved) |
| `10` | `assumptions` false (or contradictory under `spock prove`) |
| `11` | Deadlock |
| `12` | Invariant, inductive obligation, or declared range type violated |
| `13` | Step property or temporal property violated |
| `15` | `spock prove` or `--symbolic`: solver returned `unknown` or timed out |
| `150` | Parse/type error, runtime spec evaluation error (overflow, missing key, a negative `Nat`, etc.), or a `--max-distinct` or memory stop |

The other commands:

| Command | Exit codes |
|---|---|
| `trace`, `trace check` | `0` a behavior matches, `12` / `13` an invariant or a step property breaks along it, `14` no behavior matches, `16` it matches but fails a `--require-*` / `--max-stutters` gate, `150` an error (a missing file, an unknown action) |
| `test` | `0` every selected `test` block met its `expect`, or none was found; `1` one didn't; `2` a bad `--entry-bin` or `--runtime-cmd`, or `--snapshot` without `spock cloud`; `150` a spec error |
| `lint` | `0` with or without findings; `150` a spec that doesn't load |
| `migrate` | `0`; `1` the input doesn't parse or the output doesn't type-check |
| `fmt --check` | `0` formatted, `1` not, `150` an error |
| `daemon status` | `0` running, `1` not running |
| any | `2` a wrong command line |

## `--json` Output Schemas & Value Encoding

`check` and `prove` write JSON lines: one report per selected model, each on its own line.
Parse each line on its own. Every report has `"version": 1`, `"spec"`, `"model"`,
`"outcome": { "kind": ..., ... }`, `"seconds"` and `"unchecked": [...]`, and then how it was
graded: `"expected"` (the model's `expect`, or `null` if it didn't load),
`"expectation_matched"` and `"passed"`. Count the lines whose `passed` is true; there is no
summary document. `trace --json` is one object. A model checked once for each
implementation of a trait has the bracketed name, as
`"every_store[store::Store<Key, Val>=store::Mem]"`.

The other commands' `--json`:

- **`lint --json`**: one object per model, `{version: 1, spec, model, lints: [..]}`; each
  lint has `code`, `severity`, `class` (`spec-bug`, `simplify`, `soundness`, `exact`,
  `configuration`), `message`, `location`, `fix`, `verify`, `breaks` and, with `--measure`,
  `measured`. A spec that doesn't load gives `{"error": .., "spec": ..}` instead.
- **`migrate --json`**: `{code, diagnostics, formatted, optimizations, typecheck_errors}`;
  `code` is the `.spock` text.
- **`trace gen --json`**: `{spec, model, strategy, seed, cache_hit, elapsed_ms,
  covered_actions, total_leaf_actions, distinct_states, traces}`.
- **`test --json`** and **`test --list --json`**: see [`testing-real-code.md`](testing-real-code.md); with
  no `test` block, `[]`.
- **`daemon status --json`**: `version`, `pid`, `socket`, `uptime_ms`, `requests_served`,
  `prewarmed_count`, `watched_dirs`, `cached_models`, ..

### stderr under `--json`

Since 0.16.0, `--json` makes every non-empty line on stdout **and** stderr a JSON object, with
no color codes, for `check`, `prove` and `trace`. A tool can merge the two streams and parse
every line. The stderr lines are not reports: they have `version`, `kind`, `message` and,
when they're about one model, `spec` and `model`; a `diagnostic` also has `detail`, the
error as the text output prints it.

| `kind` | When |
|---|---|
| `note` | Information, such as `spock: answered from the cache (checked ..)` |
| `diagnostic` | An error in a spec or a trace, also reported on stdout as an `error` outcome |
| `error` | A failure before any model runs: `no models named `x` found`, a bad `--config`, no `./spec`, a bad `--max-memory` |

There is no `--json-out FILE`. The 0.16.0 release notes name it, but it was taken out before
the tag in favor of these streams: redirect stdout instead (`--json > report.jsonl`).

### Value Encoding
- `Bool` / `Int` / `Nat`: JSON boolean / integer.
- `String` and `Char`: a JSON string, as an atom is. Floats: a JSON number.
- `Rational`: a reduced fraction as a string, `"1/3"` (`"0"`, `"5"` when whole). A trace line may also
  write `"0.25"` or a JSON number.
- A ghost field: keyed with its `#`, `"#sent": 2`. A trace line may leave it out; `spock trace`
  computes it.
- Fixed-width integers: `{"type": "u8", "value": "255"}`, the value a decimal string (spock prints `255u8`).
- Atoms & fieldless enum constructors: JSON string (`"w1"`, `"Idle"`).
- Constructors with positional payload: `{ "Busy": 0 }` (single) or `{ "Pair": [a, b] }` (multiple).
- Constructors with named fields: `{ "PreparedMsg": { "rm": "r1" } }`.
- Structs: JSON object in declaration order.
- Sets / Sequences / Tuples: JSON arrays.
- Maps: array of `[key, value]` 2-element arrays.
- An `any Trait` field: its implementation's struct, with no name of the implementation.
- An action from another module carries its module: `"acked_writes::State::write"`.

### Key Top-Level Fields by Mode
- **`spock check --json`**: `outcome.kind` in `ok | assumption | invariant | step_property | property | deadlock | error` (`location: { file, line, column }`); `distinct`, `generated`, `depth`, `trace: [{ action, args, state }]`, plus optional `back_to` (0-based loop index in `trace`) and `back_step: { action, args }` for looping temporal lassos, and `trace_kind` when the trace is not a behavior that breaks the property: `"branching_prefix"` (a path to the state where a branching check fails) or `"probability_initial"` (an initial state where a probability property fails). The always-part of a temporal property (`always(fn(s: State) { .. })`) reports as `invariant`, with the property's name. A passing top-level `possibly` or `possibly_fair` adds `witnesses: [{ name, kind: "reachability" | "fair_reachability", trace }]`: one shortest path to the target, after every initial state was checked; `trace` stays empty.
- **`spock check --symbolic --json`**: `mode: "symbolic"`, `depth_checked`, `outcome.kind` in `ok | assumption | invariant | step_property | unknown | error`, `trace`.
- **`spock prove --json`**: `outcome.kind` in `proved | failed | unknown | error`; counts `obligations`, `proved`, `failed`, `unknown`; `failures[]` (`kind`, `label`, `action`, `target`, `pre`, `post`, optional `reachability: { kind: "reachable", steps, witness } | { kind: "unreachable", depth }`) and `unknowns[]` (`kind`, `label`, `reason`), each only when it isn't empty. Contradictory `assumptions` give `failed`, with a `vacuity` failure.
- **`spock trace --json`**: `outcome.kind` in `matches | coverage | invariant | step_property | diverges | error`, with `line`; on `diverges`, `outcome.misses[]` with `from` and `why` (`not_enabled`, `arguments`, or `differs` listing `{ path, seen, spec }`); `trace` (the file), `states`, `matched`, `most`, `generated`, `behavior: [{ line, action, args, state }]`, and `"coverage": { actions, leaf_actions, missing_actions, observed_fields, spec_fields, missing_fields, stutters }`. Since 0.18 `coverage` is there on every outcome but `error`; for a run that diverges or breaks a rule, it counts only the lines that matched.
- An initial state's step has `"action": null` in a `check` trace, and in `behavior`.

### What `unchecked` covers

The search stops at the first state that breaks an invariant (an always-part included) or a
step property, or that has no step. Temporal properties (liveness, branching, past and
probability) are checked after the search is complete, and stop at the first that breaks.
`unchecked` lists only the temporal properties the run didn't fully check. So when an
invariant breaks, the other invariants and step properties were checked only on the states
reached so far, and `unchecked` doesn't say so.

## Rendering Single Traces as Mermaid (`scripts/trace_to_mermaid.py`)

`spock` does not emit full reachable state graphs, so full-graph statecharts remain `statechart`'s job. To visualize a single failing path, CTI, or trace run as Mermaid `stateDiagram-v2`, pipe `--json` or `.jsonl` into [`../scripts/trace_to_mermaid.py`](../scripts/trace_to_mermaid.py):

```console
$ spock check spec.spock --json --exact --model bug > out.jsonl; python3 scripts/trace_to_mermaid.py out.jsonl --diff-only
$ spock check spec.spock --json --model live 2>&1 | python3 scripts/trace_to_mermaid.py --witness State::can_recover
$ spock check spec.spock --json > all.jsonl; python3 scripts/trace_to_mermaid.py all.jsonl --model bug
$ spock check spec.spock --symbolic --json --model bug > sym.jsonl; python3 scripts/trace_to_mermaid.py sym.jsonl
$ spock prove spec.spock --json --model proof > prove.jsonl; python3 scripts/trace_to_mermaid.py prove.jsonl --failure-index 0
$ spock trace spec.spock run.jsonl --json > trace.json; python3 scripts/trace_to_mermaid.py trace.json
$ spock trace gen spec.spock --model fixed | python3 scripts/trace_to_mermaid.py --diff-only
$ python3 scripts/trace_to_mermaid.py run.jsonl --fields pc,rm --direction LR -o trace.mmd
```

- Reads one report (0.11.0 and 0.13.0 write one object), or JSON lines of reports from `check` and `prove`. With several reports, `--model NAME` picks one; without it the script lists the models and stops. It skips the `note`, `diagnostic` and `error` lines spock writes on stderr, so `2>&1` is fine.
- A run's lines may have only `action`, `args` and `state`, as `spock trace` reads them. A line with another key is refused, naming the first such key in sorted order, as spock does. So are the reports of `spock test` (`--json` and `--list --json`), `spock lint`, `spock migrate` and `spock trace gen --json`, which hold no run; before skill 1.7.1 each was drawn as one box of its fields. Each error says where to get a run: a failing test's `replay` command, or `spock trace gen` with `--count 1` (with `--count N` it prints headers between the runs) or `--out DIR` (a file per run).
- A passing `possibly` or `possibly_fair` report draws its witness, the first or the one `--witness NAME` names, with a note that it is one example path, not every path.
- Renders three input classes with distinct omitted-field semantics:
  - **Complete model states** (`spock check --json`, `--symbolic --json`, `spock prove --json`): draws `[*]` for reachable traces/witnesses and omits `[*]` for unreached CTIs.
  - **Reconstructed conforming behaviors** (`spock trace --json`): renders complete reconstructed `behavior` steps (including `L{line}` / `hidden` tags and `Diverge` misses).
  - **Partial runtime observations** (raw `.jsonl` / NDJSON arrays, including the run `spock trace gen` prints): preserves action-only lines (`{"action":"increment"}`) as `(unobserved)` states with labeled edges, tracks cumulative last-observed values under `--diff-only`, and never mislabels omitted fields as `(removed)`.
- Marks: the state where a rule breaks is red (`breaks`), with a note naming the rule. A liveness lasso (`back_to`) breaks its rule by repeating forever, so every state of its loop gets a dashed border (`repeats`, as in `statechart`) instead, and the note says `goes back to Init and repeats forever, so it breaks property …` (or `repeats here forever` for a stutter). A `branching_prefix` note says the rule is about the paths that can start at that state, and a `probability_initial` note that it is about all the runs that start there.
- When the search stopped at a broken invariant, step property or deadlock, the note adds `spock stops at the first rule it finds broken, so other rules may break too`. When the report lists `unchecked` rules, it adds `this run did not check all of …`. A report with `expected` gets a comment such as `%% expect = invariant(State.safe): met`.
- A map is shown as `{k: v}`, and a fixed-width integer as spock prints it (`254u8`). spock's JSON writes a map, a `Set<(K, V)>` and a `Seq<(K, V)>` alike, as a list of `[key, value]` pairs, so any list of pairs is shown that way. Under `--diff-only`, a changed map prints only its changed entries (`status[w1] = Busy(0)`, `m[k] = (removed)`), unless replaying them on the value before wouldn't give the new value, as for a reordered sequence of pairs or a new key ahead of old ones; then it prints whole. `notes/spock/trace_to_mermaid/diff_only.spock` checks that rule.
- A colon in an arrow's label or a note is written as `#58;`, because Mermaid 10 and 11 can't parse it there.
- Options: `--model NAME`, `--witness NAME`, `--diff-only` (show only the fields and map entries that changed relative to the previous state or last observed value), `--fields f1,f2`, `--failure-index N` (`prove` failures), `--direction TB|LR`, `--title TEXT`, and `-o FILE`.
