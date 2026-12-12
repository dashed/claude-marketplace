# Spock CLI, Exit Codes, Caching, & JSON Schemas

Checked against spock 0.17.0, built from the `v0.17.0` tag, and its
`crates/spock/src/main.rs`, `crates/spock_report/src/json.rs`, `tests/json_streams.rs`,
RFD0021 and RFD0024. What changed since 0.13.0 is in "Install" in [`../SKILL.md`](../SKILL.md).

The text output is for people: a line per model ending in `🖖`, a Spock quote after a
counterexample, and a summary. Tools should read `--json`.

## Commands & Options

### Suite commands: `spock`, `spock check`, `spock prove`

Both take the same selection and grading options. Bare `spock` is `spock check` with the
same arguments. `spock test` was removed in 0.14.0: it exits `2` and names `spock check`.

| Option | Default / Purpose |
|---|---|
| `[PATHS...]` | `.spock` files or directories, searched recursively (default `./spec`; a missing directory or an empty selection exits `150`). A file with several models runs them all. A file with no model is a library: skipped in a directory, an error when named |
| `--model <NAME>` | Run only models with exactly this name, in every selected file |
| `--filter <SUBSTR>` | Run only models whose `"<file> <model>"` contains `<SUBSTR>` |
| `--workers <N>` | One worker budget for the whole run, not per model (default `$SPOCK_WORKERS`, else one per core) |
| `--quiet` | Print a dot per model (`E` for a failure), then only the unexpected results and a summary. Grading is the same |
| `--ignore-expect` | Pass or fail on the raw outcome, not on `expect`; `check` and `prove` then exit with the raw codes below |
| `--json` | One JSON line per model on stdout, and only JSON lines on stderr (below) |
| `--no-cache` / `--cache-dir <DIR>` | Skip the result cache, or keep it in `DIR` (default `$SPOCK_CACHE_DIR`, else the OS user cache dir) |
| `--root <DIR>` | Read every `use` from `DIR`; without paths, also select `DIR`. Otherwise the root is the nearest directory named `spec` above the entry file, else the entry's directory |
| `--max-distinct <N>` | `check`: stop a model with an error after `N` distinct states |
| `--config <FILE>` / `--no-config` | `check`: read defaults from `FILE`, or ignore `spock.toml` |

Without `--quiet`, `check` prints each model's full report, expected counterexamples too,
then a line per model (`ok    jobs.spock three_workers (ok)`, or `FAIL ...` with what it
expected and got), then `2 models: 2 passed, 0 failed`.

### `spock check` options

| Flag | Default / Purpose |
|---|---|
| `--ir` | Print the selected models' lowered IR instead of checking them |
| `--gpu` | Check safety on the GPU (RFD0010: Metal on macOS, CUDA on Linux). stderr says so, or says why a model is ineligible (temporal `properties`, `symmetry`, fixed-width integers, `Nat`, ...) before checking it on the CPU. A violation is replayed on the CPU for the same shortest behavior. Never answers from the cache; conflicts with `--symbolic` (exit `2`) |
| `--symbolic` | Bounded SMT checking (RFD0009) instead of explicit search. Without it, a model with unbound types or constants is sent to `spock prove` |
| `--depth <N>` | Step depth for `--symbolic` (default `10`) |
| `--solver <z3\|cvc5>` | SMT solver for `--symbolic` (default `z3`, which must be on `PATH`) |
| `--timeout <SECS>` | Per-query solver timeout for `--symbolic` (default `30`) |
| `--dump-smt` | Print the SMT-LIB2 transcript when running `--symbolic` |
| `--no-gpu` | Check on the CPU even when `spock.toml` asks for the GPU |
| `--coi` / `--no-coi` | Leave out state fields that no invariant, guard or error depends on (on by default, for safety and deadlock) |
| `--por` / `--no-por` | Take one order of steps that can't affect each other (on by default, for safety and deadlock) |
| `--reduce` / `--exact` | Both reductions on (the default), or both off: every state, as TLC counts them |

**The reductions.** For invariants, step properties and deadlock, the default search leaves
out fields that can't change a verdict and orders of independent steps, so a model can
reach 10 to 30 times fewer states than `--exact` on specs with bookkeeping fields or
independent components. A field that only records (a last-action tag, a tally no guard
reads) is left out; one a guard reads stays. A left-out field whose type has a range is
still checked against it. The verdict is the same, and a counterexample is replayed on the
full state so every field prints. Since 0.17 an unread `#ghost` field is left out too, on
liveness and fairness models as well, unless computing it could stop the check (an `Int`
`+` that might overflow keeps it; a `Bool` flag is dropped). Two cautions, in 0.16.0 and
0.17.0 ([leostera/spock#58](https://github.com/leostera/spock/issues/58)):

- Compare state counts with TLC, with an older spock or in a test only under `--exact`.
- A counterexample found under partial-order reduction can be longer than the shortest, with
  wrong step names. With `a` and `b` raised by independent actions `inc_a` and `inc_b` and the
  invariant `a < 2`, the default search printed 6 states, each labelled `inc_a`, three of
  which raised `b`; `--exact` (or `--no-por`) printed the 3-state behavior. Before reading,
  rendering or reporting a counterexample, check it again with `--exact`.

### `spock prove` options

| Flag | Default / Purpose |
|---|---|
| `--solver <z3\|cvc5>` | SMT solver (default `z3`, which must be on `PATH`) |
| `--timeout <SECS>` | Per-obligation timeout (default `10`) |
| `--no-vacuity` | Skip checking that `assumptions` can all hold |
| `--dump-smt` | Print the SMT-LIB2 transcript of failed or `unknown` obligations |
| `--triage-depth <N>` | Search up to `N` steps from `init` for each CTI pre-state (`0` disables; default `6`) |

`prove` prints its progress on stderr (`proving spec.spock unbounded: preparing`, phases and
obligation counts, never a state count). `--quiet` and `--json` turn it off.

### `spock trace [OPTIONS] <SPEC> <TRACE>`

`<TRACE>` is an NDJSON file, human trace text formatted as `spock check` prints, or `-` for
stdin. It never reads `expect` and has no `--no-cache` (exit `2`).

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
| `--json` | Emit structured JSON report (`behavior`, `misses`, `coverage`) |

### `spock fmt [--check] [PATHS...]`

Formats `.spock` files and directories (default `./spec`, libraries too), or stdin to stdout
with `-` (no imports loaded, no model checked). Four spaces, a 100-column target, LF. It
keeps comments, literal spellings, parentheses and item order, and flattens
`any p: P { any { a(p), b(p) } }` to `any p: P { a(p), b(p) }`. It does not turn a Boolean
`any` into `exists`. `--check` writes nothing and exits `1` when a file needs formatting.
Invalid syntax in any selected file stops every write; a read-only file or a symlink is not
written.

### `spock types [--model NAME] [--root DIR] <SPEC>`

Writes TypeScript declarations for the model's JSON trace lines to stdout: `InitEvent`,
`StepEvent`, `TraceEvent`, `ActionArgs`, and a type for each spec type. Use
`satisfies InitEvent` on a recorder's first line and `satisfies StepEvent` on the others.
It checks a line's shape, not whether its step can happen, so still run `spock trace`.
A `Rational` field is `number | string`, and a ghost field is keyed `"#name"`, optional in an
observation like every field.

### `spock generate <SPEC> --model NAME [--json]`

Lists, without searching, what the model says a test of the code should reach: its
actions and parameters, the guards (`require`) of each action and the fields each writes
(`--criteria actions,guards,writes`; default `guards,writes`, and actions are always in).
`--search` searches for each opportunity within `--max-distinct` (default `10000`) and
keeps those it can't reach in the list. `--test ID` searches for one opportunity by its
stable ID. Save the replay inputs, run them on the real code, and check what it does with
`spock trace` (RFD0016); a matched replay is not a proof about every run.

### `spock init [DIR]` and `spock.toml`

Writes a commented `spock.toml` (and never replaces one). Bare `spock` and `spock check`
read the nearest one, up to the Git root; no other command does. Its only settings:

```toml
[check]
max_distinct = 1_000_000   # stop with an error (not a proof) after this many states
gpu = true                 # try the GPU, falling back to the CPU
```

A flag on the command line wins over the file, field by field. An unknown key, bad TOML or
an unreadable file exits `150` before checking. It doesn't move `./spec` or the `use` root.

### `spock lsp`

A language server on stdin and stdout, for editors: the compiler's diagnostics, hover,
inlay types, formatting, symbols and go to definition, unsaved imported buffers included.
It never checks or proves a model. Neovim and VS Code integrations are in upstream
`editors/`.

### `spock skill`

Prints the upstream `SKILL.md` that the binary was built with.

## Not in 0.17.0: `main` after the tag

Six commits after `v0.17.0` (to `53d7304`, 2026-12-12) add commands this skill doesn't cover
and that weren't released: `test name { .. }` blocks run by `spock test` (`mode = dst` or
`mode = drive`), `spock trace check|gen|drive`, a `spockd` daemon with `spock daemon`,
`spock mcp` (Model Context Protocol on stdio, backed by `spockd`) and `spock migrate`
(TLA+ `.tla`/`.cfg` to `.spock`). At `53d7304` `main` doesn't build: `crates/spock/src/main.rs`
declares `mod migrate_cmd`, whose file isn't in the commit. In 0.17.0 `spock test` still
exits `2`.

## Caching & Environment Variables

- **`SPOCK_CACHE_DIR`**: Overrides the default cache location (`--no-cache` bypasses reading & writing; use `--no-cache` when benchmarking). Cache keys incorporate the spec, transitive `use` files, model, options, and compiler build. `spock check --gpu` neither reads nor writes the cache, and `spock trace` has no cache.
- **`SPOCK_WORKERS`**: The worker budget when `--workers` isn't given. An invalid value is an error.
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
| `150` | An error in a spec, in the selection, in `spock.toml`, or in the checker |

Unknown, unchecked, empty proof scope and errors never meet an `expect`. `spock prove` grades
only a failure of `init` as an expected violation: a counterexample to induction stays
incomplete, even when triage reaches it.

With `--ignore-expect`, `check` and `prove` exit with the raw outcome, as 0.13.0 did:

| Code | Meaning |
|---|---|
| `0` | Passed (`check` ok, `prove` all obligations proved) |
| `10` | `assumptions` false (or contradictory under `spock prove`) |
| `11` | Deadlock |
| `12` | Invariant, inductive obligation, or declared range type violated |
| `13` | Step property or temporal property violated |
| `15` | `spock prove` or `--symbolic`: solver returned `unknown` or timed out |
| `150` | Parse/type error or runtime spec evaluation error (overflow, missing key, a negative `Nat`, etc.) |

`spock trace`: `0` a behavior matches, `12` / `13` an invariant or a step property breaks
along it, `14` no behavior matches, `16` it matches but fails a `--require-*` /
`--max-stutters` gate, `150` an error. `spock fmt --check`: `0` formatted, `1` not, `150` an
error. A wrong command line, `spock test` included, exits `2`.

## `--json` Output Schemas & Value Encoding

`check` and `prove` write JSON lines: one report per selected model, each on its own line.
Parse each line on its own. Every report has `"version": 1`, `"spec"`, `"model"`,
`"outcome": { "kind": ..., ... }`, `"seconds"` and `"unchecked": [...]`, and then how it was
graded: `"expected"` (the model's `expect`, or `null` if it didn't load),
`"expectation_matched"` and `"passed"`. Count the lines whose `passed` is true; there is no
summary document (`spock test --json` had one). `trace --json` is one object. A model checked
once for each implementation of a trait has the bracketed name, as
`"every_store[store::Store<Key, Val>=store::Mem]"`.

### stderr under `--json`

Since 0.16.0, `--json` makes every non-empty line on stdout **and** stderr a JSON object, with
no color codes, for `check`, `prove`, `trace` and `generate`. A tool can merge the two streams
and parse every line. The stderr lines are not reports: they have `version`, `kind`,
`message` and, when they're about one model, `spec` and `model`.

| `kind` | When |
|---|---|
| `note` | Information, such as `spock: answered from the cache (checked ..)` |
| `diagnostic` | An error in a spec or a trace, also reported on stdout as an `error` outcome |
| `error` | A failure before any model runs: `no models named `x` found`, a bad `--config` |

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
- **`spock prove --json`**: `outcome.kind` in `proved | failed | unknown | error`; counts `obligations`, `proved`, `failed`, `unknown`; `failures[]` (`kind`, `label`, `action`, `target`, `pre`, `post`, optional `reachability: { kind: "reachable", steps, witness } | { kind: "unreachable", depth }`); `unknowns[]` (`kind`, `label`, `reason`).
- **`spock trace --json`**: `outcome.kind` in `matches | coverage | invariant | step_property | diverges | error`; `states`, `matched`, `most`, `generated`, `behavior: [{ line, action, args, state }]`; on `diverges`, `misses[]` with `from` and `why` (`not_enabled`, `arguments`, or `differs` listing `{ path, seen, spec }`); plus `"coverage": { actions, leaf_actions, missing_actions, observed_fields, spec_fields, missing_fields, stutters }`.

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
$ python3 scripts/trace_to_mermaid.py run.jsonl --fields pc,rm --direction LR -o trace.mmd
```

- Reads one report (0.11.0 and 0.13.0 write one object), or JSON lines of reports from `check` and `prove`. With several reports, `--model NAME` picks one; without it the script lists the models and stops. It skips the `note`, `diagnostic` and `error` lines spock writes on stderr, so `2>&1` is fine.
- A passing `possibly` or `possibly_fair` report draws its witness, the first or the one `--witness NAME` names, with a note that it is one example path, not every path.
- Renders three input classes with distinct omitted-field semantics:
  - **Complete model states** (`spock check --json`, `--symbolic --json`, `spock prove --json`): draws `[*]` for reachable traces/witnesses and omits `[*]` for unreached CTIs.
  - **Reconstructed conforming behaviors** (`spock trace --json`): renders complete reconstructed `behavior` steps (including `L{line}` / `hidden` tags and `Diverge` misses).
  - **Partial runtime observations** (raw `.jsonl` / NDJSON arrays): preserves action-only lines (`{"action":"increment"}`) as `(unobserved)` states with labeled edges, tracks cumulative last-observed values under `--diff-only`, and never mislabels omitted fields as `(removed)`.
- Marks: the state where a rule breaks is red (`breaks`), with a note naming the rule. A liveness lasso (`back_to`) breaks its rule by repeating forever, so every state of its loop gets a dashed border (`repeats`, as in `statechart`) instead, and the note says `goes back to Init and repeats forever, so it breaks property …` (or `repeats here forever` for a stutter). A `branching_prefix` note says the rule is about the paths that can start at that state, and a `probability_initial` note that it is about all the runs that start there.
- When the search stopped at a broken invariant, step property or deadlock, the note adds `spock stops at the first rule it finds broken, so other rules may break too`. When the report lists `unchecked` rules, it adds `this run did not check all of …`. A report with `expected` gets a comment such as `%% expect = invariant(State.safe): met`.
- A map is shown as `{k: v}`, and a fixed-width integer as spock prints it (`254u8`). spock's JSON writes a map, a `Set<(K, V)>` and a `Seq<(K, V)>` alike, as a list of `[key, value]` pairs, so any list of pairs is shown that way. Under `--diff-only`, a changed map prints only its changed entries (`status[w1] = Busy(0)`, `m[k] = (removed)`), unless replaying them on the value before wouldn't give the new value, as for a reordered sequence of pairs or a new key ahead of old ones; then it prints whole. `notes/spock/trace_to_mermaid/diff_only.spock` checks that rule.
- A colon in an arrow's label or a note is written as `#58;`, because Mermaid 10 and 11 can't parse it there.
- Options: `--model NAME`, `--witness NAME`, `--diff-only` (show only the fields and map entries that changed relative to the previous state or last observed value), `--fields f1,f2`, `--failure-index N` (`prove` failures), `--direction TB|LR`, `--title TEXT`, and `-o FILE`.
