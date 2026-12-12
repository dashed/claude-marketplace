# Trace Validation (`spock trace` & `spock_trace` Crate)

Checks actual execution runs (NDJSON logs or live Rust test telemetry) against a `.spock` model without writing a custom TLA+ trace spec (RFD0008, RFD0016, `crates/spock/src/trace.rs`, `crates/spock_trace/src/*`), checked against spock 0.17.0 (the `v0.17.0` tag).

Contents: CLI trace format · typed recorders (`spock types`) · choosing runs
(`spock generate`) · test-runner packages · recording runs from a test suite ·
`spock_trace` in Rust (and `turmoil` simulations) · Tear (`tear_spock`, `tear-spock`) ·
the atomicity rule

## CLI Trace Format & Partial Observations

Each NDJSON line (or element of a JSON array) describes one observation:

```json
{"state":{"todo":[0,1,2],"done":[]}}
{"action":"take","args":["w1"],"state":{"todo":[1,2]}}
{"state":{"todo":[1,2],"done":[0]}}
```

- **First line**: Treated as an initial state observation matching `init` (`"action"` on line 1, if supplied, must name `init` — `State::init` or `"init"`).
- **Partial `state`**: Omitted struct fields are existential (anything allowed by the spec matches). Individual map keys or sequence indices can use dotted/bracketed paths (`{"status[w1]": "Idle", "log[0]": 42}`).
- **Unknown arguments**: Pass `null` (`_` in spock notation) inside `"args"` for an unobserved positional parameter; outside `args`, JSON `null` encodes `Option::None` for `Option<T>` fields and is an error (exit `150`) on any other field, as is `{}` for a struct that has fields. Leave a field out to say it wasn't observed.
- **Ghost fields (0.17)**: leave a `#field` out of every line; `spock trace` computes it from
  the steps it matches, so invariants over it still check. `--require-all-fields` counts it,
  though, and fails a complete trace (`state fields observed 3/4: never observed #sent`):
  list the real fields with `--require-fields` instead.
- **`Rational` values (0.17)**: `"1/3"`, `"0.25"` or a JSON number.
- **Unnamed action (`"action"` omitted)**: Matches any single step of `next` OR a pure stutter (state unchanged).
- **Unlogged internal steps (`hidden = [State::lose]`)**: Any number of steps from `hidden` actions may execute silently between two consecutive trace lines.
- **Safety checks during trace matching**: On every initial, hidden, and logged state/step, `spock trace` validates range invariants, model `invariants` (exit `12`), and `step_properties` (exit `13`).
- **Diagnostic precision**: When no behavior matches (exit `14`), `spock trace` prints the exact 1-based failing line, the longest conforming prefix, whether the action wasn't enabled / arguments didn't match / successor fields differed (`path`, `seen`, `spec`).
- **Coverage gates**: Pass `--require-all-actions`, `--require-actions a,b`, `--require-all-fields`, `--require-fields f,g`, and `--max-stutters N` so incomplete traces exit `16` instead of passing vacuously. A nested struct's fields are covered one by one (`coverage.spec_fields` lists `p.a`, `p.b`), so `--require-fields p` needs every `p.*` path and `--require-fields p.a` needs one. Pass `-` as `<TRACE>` to read from stdin.
- **No `expect`, no cache**: `spock trace` never reads the model's `expect`, so a bad run can't pass as an expected bug, and it has no `--no-cache` (exit `2`). `--root DIR` sets where its `use`s are read from.
- **What a match shows**: one finite run matched. It says nothing about other runs, liveness, or whether the log captured every step.
- **Refused on a trace** (exit `150`, `run spock check instead`): a model with branching or past properties, or with `random`. Check those with `spock check`, and trace a model without them.

## Typed Recorders (`spock types`)

`spock types spec.spock --model NAME > spec-trace.ts` writes TypeScript types for the
model's trace lines. Annotate the recorder's first line with `satisfies InitEvent` and each
later line with `satisfies StepEvent`, so a misspelled action or a wrong argument tuple
fails to compile. The types check shape only: integers are `number` (exact only up to
2^53, and with no bounds), and fixed-width values are tagged strings
(`{"type": "u8", "value": "255"}`). Still check the recorded lines with `spock trace`.

## Choosing Runs to Record (`spock generate`)

`spock generate spec.spock --model NAME --json` lists, without searching, the actions and
parameters, the guards (`require`s) and the field writes a test of the code should reach,
each with a stable ID. `--search` looks for a path to each within `--max-distinct` states
(default `10000`) and keeps the ones it can't reach visible; `--test ID` searches for one.
Use the replay inputs it finds to drive the real code, record what the code does, and pass
that recording to `spock trace`. Don't feed the model's predicted states back as the
observation: the point is to compare the code with the model.

## Test-Runner Packages

Upstream `plugins/<registry>/<package>/` (it was `integrations/` before 0.16) has a package
for each of these, with a core that records and a thin adapter for the test framework:

| Language | Packages |
|---|---|
| Python | `spock-trace`, `pytest-spock` (`@pytest.mark.spock`, a `spock` fixture) |
| JavaScript / TypeScript | `spock-trace`, `jest-spock` (`toConformTo`), `vitest-spock`, `tear-spock` |
| Go | `spocktest` (`spocktest.Expect`, `log/slog`) |
| Ruby | `spock-trace`, `minitest-spock` |
| Elixir, Erlang, Gleam | `spock` (Hex core), `ex_unit_spock`, `gleeunit_spock` |
| Kotlin / JVM | `spock-trace`, `spock-junit5` |
| C# | `Spock.Trace`, `Spock.Xunit` |
| Swift | `xctest-spock` |

Each records a real implementation's post-states as NDJSON, pipes them into
`spock trace SPEC - --model NAME --json`, and reads the exit code and outcome kind
(`0`/`matches`, `12`/`invariant`, `13`/`step_property`, `14`/`diverges`, `16`/`coverage`,
`150`/`error`). They find the binary through `SPOCK_BIN` or `PATH`; keep it, the package and
the specs on one release (0.17.0). Check which ones are published on your registry before
depending on one (`tear-spock`, `vitest-spock` and `spock-cli` are on npm at 0.17.0); otherwise copy the
pattern. For a model whose state holds an `any Trait`, pass a model that names one
implementation: `spock trace` refuses one that would be checked once per implementation.

## Recording Runs From a Test Suite

A test suite that already drives the code can record a trace of every run and check each
one. Then every test that reaches the code checks the order of its steps, not only the test
written for one order. In a [pilot](https://github.com/dashed/claude-marketplace/tree/master/notes/statechart/conformance) on a command that runs as three processes, an old ordering
bug put back failed 2 of its 84 tests; with each run checked by `spock trace`, 64 of the 73
tests that ran the command failed.

- **One file per run.** Give each test its own trace folder, for example with an autouse
  pytest fixture that sets an environment variable to a folder named for the test, and have
  each process the code starts write its own file there. Check each file. One run rarely
  takes every action, so gate the set, not each run: fail when an action is in every
  run's `coverage.missing_actions` (`--json`), so a recorder that stopped logging fails. In
  Rust, `check_dir` and `assert_coverage` (below) do this for a folder. `coverage.actions`
  counts a hidden step wherever spock placed it, so the gate can't show that a hidden
  action happened.
- **Log what the process sees, not the model's state.** Write the action and the facts the
  process can observe after it: which files exist, an exit code, a flag, whether a child
  still runs. Don't compute the spec's phase or program counter in the recorder: a recorder
  that writes the next phase predicts the model instead of testing it. Write the phase
  only where the code knows it, such as at start and at exit.
- **Log each fact on every line.** A field that a line leaves out may hold any value, so
  spock may place a hidden step anywhere it fits. With `hidden = [State::stop]`, this trace
  matches with the hidden `stop` before line 2:

  ```json
  {"state":{"x":0}}
  {"action":"step","state":{"x":1}}
  {"action":"step","state":{"x":2,"stopped":true}}
  ```

  With `"stopped":false` on lines 1 and 2, `stop` falls between lines 2 and 3, where it
  happened.
- **A match explains a run; it doesn't record it.** In `--json`, each step of `behavior`
  has the trace `line` it matched, and a hidden step has `"line": null`: its place is one
  that fits, not one that was seen. To measure what a test drives, count only the steps
  with a `line`, and only the fields that those steps fix.
- **Choose the grain.** Keyed on one field, such as a phase, two runs can look the same
  though they differ in a field that decides what happens next. Add that field to the key
  when a logged step fixes it.
- **Prove the check can fail.** Check the same traces against a bug variant (`..fixed;` with
  one constant flipped). The runs that reach the difference must diverge (exit `14`). If
  they all still match, the traces are too partial to check that rule.
- **Write each line when it happens.** A process killed with SIGKILL keeps the lines it
  flushed. Coverage tools write at exit, so they keep nothing of it.
- **Make hidden what no process logs:** a kill or Ctrl-C from outside, a child that ends
  while no one waits, and a step the process can die inside of, after its effect and before
  its line (such as starting a child process).
- **Log from the code.** A recorder that wraps functions by name from outside (a
  `sitecustomize.py` or a monkeypatch) logs nothing after a rename, and the runs stop
  reaching the steps. Log under an environment variable in the code itself, and keep the
  coverage gate.

To use the traces to decide which tests to cut or add, see the `test-sloc-cut` skill's
behavior oracle.

## Using `spock_trace` in Rust Projects

Crate location: `crates/spock_trace` (`version = "0.17.0"` on crates.io, `Cargo.toml` features: `default = ["check"]`, `tracing`, `log`, `turmoil`, `full` = all of them). A relative spec path resolves from the current directory or up from `CARGO_MANIFEST_DIR` to the workspace root, and on `main` the spec's `use`s are read from the root inferred from that path, as `spock check` does.

Depend minimally in library/production crates (`default-features = false` avoids pulling in `spock_engine`/`spock_smt`), and enable `check`/`tracing`/`log` in `[dev-dependencies]`:

```toml
[dependencies]
tracing = "0.1" # production code only emits normal tracing events

[dev-dependencies]
spock_trace = { version = "0.17", features = ["full"] }
serde_json = "1"
```

### 1. Explicit Recording & Assertions
```rust
const SPEC: spock_trace::Spec<'static> = spock_trace::Spec::new("specs/jobs.spock", Some("finishes"));

let trace = spock_trace::Trace::new(); // Clone shares the underlying Mutex<Inner>
trace.init(json!({ "todo": [0, 1, 2], "done": [] }));
trace.step("take", ["w1"], json!({ "todo": [1, 2] })); // `args` can be `()`, single val, or array/tuple
trace.saw(json!({ "done": [0] }));

let matched = SPEC.assert_conforms(&trace);
// Negative control test:
SPEC.assert_diverges(&bad_trace);
// Directory batch + coverage gate:
let report = SPEC.check_dir("target/traces")?;
report.assert_coverage(&spock_trace::Coverage::new().require_all_actions().require_all_fields());
```

`Trace::to_file(path)` writes NDJSON lines incrementally; `Trace::for_test(name)` writes `<name>.jsonl` when `SPOCK_TRACE_DIR` is set.

`assert_model_ok` asserts only that the explicit check's actual outcome is `ok`; it doesn't read `expect` or prove abstract models. Check bug models and proofs with `spock check`.

### 2. Zero-Touch `tracing` Capture (`feature = "tracing"`)
Emit standard `tracing::info!` events with `target: "spock"` (or a custom target + `.with_target(...)` / `.all_targets().with_mapper(...)`):

```rust
// Production code (only depends on `tracing`):
tracing::info!(target: "spock", event = "init", x = 0, done = "[]");
tracing::info!(target: "spock", action = "incr", arg = "a", x = 1); // supports arg, args, arg0/arg1, or state/spock JSON
```

Inside `cargo test`:
- **Parallel unit tests**: `let run = spock_trace::tracing::capture();` (thread-scoped `DefaultGuard` — safe across parallel `cargo test` threads; or compose `spock_trace::tracing::Layer::new(trace)` into an existing subscriber). Also supports `Layer::new(trace).all_targets().with_mapper(|rec| ...)` to translate existing domain logs without adding `"spock"` events.
- **Multi-threaded async / `#[tokio::test]`**: Use `Layer::into_dispatch()` with `tracing::dispatcher::with_default(&dispatch, ...)`, or `Layer::try_install_global()` / `install_global()` when spawned Tokio workers emit events across threads.
- **Drop-time check**: `run.check_on_drop("specs/jobs.spock", Some("finishes"))` or `.check(...)` explicitly.

### 3. `log` Collector & Offline Log/OTel Adapters
- **`log` crate** (`feature = "log"`): `spock_trace::log::capture()` (thread-local routing) or `spock_trace::log::Logger`.
- **Existing logs / OTLP JSON** (`adapters.rs`, no `check` dependency required to parse):
  - `from_json_logs_default(ndjson)` / `from_json_logs(ndjson, mapper)` handles flat JSON logs and `tracing_subscriber::fmt().json()` (`"fields"` object).
  - `from_otel_json_default(otlp_json)` / `from_otel_json(otlp_json, mapper)` maps `OtelSpan` attributes (`spock.init`, `spock.action`, `state.*`, `spock.state.*`) into a `Trace`.

### 4. Deterministic Simulation with `turmoil` (`feature = "turmoil"`)

[`turmoil`](https://github.com/tokio-rs/turmoil) runs a Tokio system's hosts in one thread
with a simulated network: partitions, latency, lost messages, and a host order picked by a
seed. `spock_trace` runs one simulation per seed and checks every run's trace against the
spec:

```toml
[dev-dependencies]
spock_trace = { version = "0.17", features = ["turmoil"] }
```

```rust
use spock_trace::{Coverage, Spec};

const LEDGER: Spec<'static> = Spec::new("spec/stock_ledger.spock", Some("conserved"));

#[test]
fn ledger_conforms_across_seeds() {
    LEDGER
        .turmoil()
        .seeds(0..20)
        .configure(|b| { b.fail_rate(0.05); })            // a turmoil::Builder
        .coverage(Coverage::new().require_all_actions().require_all_fields())
        .assert_conforms(|sim, trace| {
            // register hosts and clients on `sim` that record their steps into `trace`
            Ok(())
        });
}
```

When a seed's run diverges, the failure names the seed, prints spock's divergence and a
`SPOCK_TURMOIL_SEED=<seed>` command that runs that seed again. Record from the code each
host runs, the values it saw, as for any trace; the coverage gate fails a set of seeds that
never took some action.

## Tear (`tear_spock` for Rust, `tear-spock` for TypeScript)

[Tear](https://github.com/anomalyco/tear) (`@anomaly/tear`) drives a real implementation
through seeded, concurrent runs (model-based testing) or generated command sequences
(property-based testing), and shrinks a failing run to its shortest sequence. These
packages check each run against the spec instead of a model written in the test, and report
a divergence as a Tear assertion, so Tear shrinks it and prints a replay token.

```toml
[dev-dependencies]
tear_spock = { version = "0.17" }
```

```rust
use serde_json::json;
use tear_spock::{Spec, SpockProperty, SpockTrial};

const LEDGER: Spec<'static> = Spec::new("examples/stock_ledger.spock", Some("conserved"));

// Model-based: inside a tear-host Test, record in `act` and check in `check`.
let mut trial = SpockTrial::new(LEDGER);
trial.check_step(0, json!({ "free": 2, "held": 0 })).unwrap();      // the initial state
trial.record_action(1, "reserve", ()).unwrap();
trial.check_step(1, json!({ "free": 1, "held": 1 })).unwrap();

// Property-based: one generated command sequence.
SpockProperty::new(LEDGER)
    .init(json!({ "free": 2, "held": 0 }))
    .step("reserve", (), json!({ "free": 1, "held": 1 }))
    .assert_conforms();
```

`check_step` returns a `ConformanceFailure` named `spock.diverges`, `spock.invariant` and so
on, whose `to_failure_wire()` is what `tear_host::Failure::assert` takes. With concurrency
of 2 or more, several actions recorded at one step become an unlabeled observation, so spock
matches any order of them. In TypeScript, `withSpock(test({ .. }), { spec, model })` from
`tear-spock` wraps an `@anomaly/tear/mbt` test the same way:
`npm install --save-dev tear-spock spock-cli @anomaly/tear`.

Keep the observed values the implementation's own: a value computed from the spec makes the
check pass whatever the code does.

## Critical Atomicity Rule

Always record a step **inside the same critical section (mutex, SQLite transaction, or lock guard)** that commits the state change! Recording after dropping the lock lets two concurrent threads interleave `mutate A -> mutate B -> log B -> log A`, producing false trace divergences against sequential specs.
