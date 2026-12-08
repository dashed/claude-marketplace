# Trace Validation (`spock trace` & `spock_trace` Crate)

Checks actual execution runs (NDJSON logs or live Rust test telemetry) against a `.spock` model without writing a custom TLA+ trace spec (RFD0008, RFD0016, `crates/spock/src/trace.rs`, `crates/spock_trace/src/*`), checked against spock `main` at `888a5fd`.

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

## Runner Integrations

Upstream `integrations/` has examples for pytest, Jest, Go, Ruby, Gleam and Erlang. Each
records a real implementation's post-states as NDJSON, pipes them into
`spock trace SPEC - --model NAME --json`, and reads the exit code and outcome kind
(`0`/`matches`, `12`/`invariant`, `13`/`step_property`, `14`/`diverges`, `16`/`coverage`,
`150`/`error`). None is a published package; copy the pattern.

## Using `spock_trace` in Rust Projects

Crate location: `crates/spock_trace` (`version = "0.13.0"`, `Cargo.toml` features: `default = ["check"]`, `tracing`, `log`, `full`). A relative spec path resolves from the current directory or up from `CARGO_MANIFEST_DIR` to the workspace root, and on `main` the spec's `use`s are read from the root inferred from that path, as `spock check` does.

Depend minimally in library/production crates (`default-features = false` avoids pulling in `spock_engine`/`spock_smt`), and enable `check`/`tracing`/`log` in `[dev-dependencies]`:

```toml
[dependencies]
tracing = "0.1" # production code only emits normal tracing events

[dev-dependencies]
spock_trace = { version = "0.13", features = ["full"] }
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

`assert_model_ok` asserts only that the explicit check's actual outcome is `ok`; it doesn't read `expect` or prove abstract models. Check bug models and proofs with `spock check` or `spock test`.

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

## Critical Atomicity Rule

Always record a step **inside the same critical section (mutex, SQLite transaction, or lock guard)** that commits the state change! Recording after dropping the lock lets two concurrent threads interleave `mutate A -> mutate B -> log B -> log A`, producing false trace divergences against sequential specs.
