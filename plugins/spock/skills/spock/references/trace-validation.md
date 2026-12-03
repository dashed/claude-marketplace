# Trace Validation (`spock trace` & `spock_trace` Crate)

Checks actual execution runs (NDJSON logs or live Rust test telemetry) against a `.spock` model without writing a custom TLA+ trace spec (RFD0008, `crates/spock/src/trace.rs`, `crates/spock_trace/src/*`).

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

## Using `spock_trace` in Rust Projects

Crate location: `crates/spock_trace` (`version = "0.11.0"`, `Cargo.toml` features: `default = ["check"]`, `tracing`, `log`, `full`).

Depend minimally in library/production crates (`default-features = false` avoids pulling in `spock_engine`/`spock_smt`), and enable `check`/`tracing`/`log` in `[dev-dependencies]`:

```toml
[dependencies]
tracing = "0.1" # production code only emits normal tracing events

[dev-dependencies]
spock_trace = { version = "0.11", features = ["full"] }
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
