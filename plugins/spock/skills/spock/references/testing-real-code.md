# Testing Real Code (`test` Blocks and `spock test`)

New in spock 0.18.0. A `test` block in a `.spock` file names a model and a real
implementation, and `spock test` runs the implementation over many seeds and checks each run
against the model, step by step. Checked with a build of the `v0.18.0` tag
(`crates/spock/src/test_cmd.rs`, `crates/spock_types/src/tests_check.rs`,
`crates/spock/src/dst_wasm/`) and the example in
[examples/testing/](examples/testing/), which runs all eight of its tests.

Contents: which tool · the `test` block · running tests and exit codes · `mode = drive` ·
`mode = dst` · `runtime = wasm` · the example · what a pass shows

## `spock test` or `spock trace`

| You have | Use |
|---|---|
| a test suite that already drives the code, or production logs | record each run and check it with `spock trace` ([trace-validation.md](trace-validation.md)) |
| code with an API you can call one step at a time | `mode = drive`: spock picks each step from the model, a driver applies it to the code and reports the state |
| code with time, disk, network or crashes that a seed can control | `mode = dst` (the default): your simulation picks the steps from a seed, spock runs it for many seeds with faults and checks every run |

`spock check` ignores `test` blocks, and `spock test` ignores models that no test names, so
both live in one file. A `test` names a model in the same file.

## The `test` Block

```rust
test pool_drive {
    model = two_slots;          // a model in this file
    mode = drive;               // dst (default) or drive
    runtime = python;           // how to start `entry` (below)
    entry = "driver/pool.py";   // read from the project root
    seeds = 20;
    steps = 12;
}

test pool_leak {
    ..pool_drive;               // inherit every setting, then override
    args = ["--bug-leak"];
    expect = diverges;
}
```

| Setting | Values | Default |
|---|---|---|
| `model` | a model in this file | required |
| `runtime` | `python`, `js`, `bun`, `node`, `ruby`, `go`, `beam`, `rust`, `wasm`, `exec`, or a name with a `spock-dst-<name>` program on `PATH` | required |
| `entry` | a string: a path from the project root, or a cargo `--bin`/`--example` name for `rust` | required |
| `args` | a list of strings, passed after `entry` | `[]` |
| `mode` | `dst`, `drive` | `dst` |
| `seeds`, `steps` | positive integers: seeds `0..seeds`, and steps for each | `100`, `100` |
| `faults` | `{ drop: 10, reorder: 20, duplicate: 5, crash: 20, partition: 5 }`, percentages `0..=100` | none |
| `coverage` | `strict`: every leaf action and every non-ghost field seen across the sweep; `partial`: no gate | `strict` |
| `expect` | `ok`, `diverges`, `coverage`, `invariant`, `invariant(Name)`, `property`, `property(Name)`, `refused_enabled` | `ok` |
| `strategy` | drive only: `coverage` (unseen actions first, 1 step in 5 random) or `random` | `coverage` |
| `shrink` | drive only: shrink a failing run with `ddmin` | `true` |
| `disabled_every` | drive only: send a step the model disables about 1 step in N; `0` sends none | none |

Each mistake is a compile error that `spock test` reports with exit `150`: an unknown setting
(`unknown test setting `sedes`; expected `model`, `runtime`, ..`), a missing `model`,
`runtime` or `entry`, a model or base test that doesn't exist, a setting given twice, and
inheritance in a cycle.

**The project root.** `entry` is read from the nearest directory above the spec that has a
`spock.toml`, `Cargo.toml`, `package.json`, `mix.exs`, `pyproject.toml` or `go.mod`, else the
directory that holds a `spec/` directory, else the spec's own directory. The command starts
there. A repository's top-level `pyproject.toml` can make it the root: put a `spock.toml`
(`spock init DIR`) beside the spec to stop the search there, as the example does.

**How each runtime starts.** `exec` runs `ENTRY ARGS`, and `rust` runs `cargo build --bin
ENTRY` (or `--example`) and then the binary, in both modes. In `mode = drive`, `python` runs
`python3 -u ENTRY ARGS` (a `.venv` or `$VIRTUAL_ENV` Python first), `bun`, `node` and `js` run
the file with Bun or Node, and `ruby` runs it. Otherwise a `spock-dst-<runtime>` program next
to `spock` or on `PATH` comes first. Without one, `mode = dst` uses a loop built into spock
for `python` and `js` (it calls the entry's `run(ctx)`), `go` runs `go run ENTRY`, `beam` runs
`mix run` with a built-in loop, and `wasm` uses spock's own WASI host; `ruby` and any other
name need the program. `--entry-bin ENTRY=PATH` (or the variable `SPOCK_ENTRY_BIN_<ENTRY>`,
upper case) runs a prebuilt program instead, and `--runtime-cmd RUNTIME=CMD` starts
`CMD ENTRY ARGS`.

## Running Tests

| Command | Does |
|---|---|
| `spock test [PATHS..]` | runs every `test` block under the paths (default `./spec`) |
| `--test NAME`, `--filter PAT`, `--mode dst\|drive`, `--runtime R` | selects tests: an exact name, a substring of `NAME` or `FILE::NAME`, a mode, a runtime |
| `--seeds N`, `--seed-start N`, `--steps N` | changes the sweep: seeds `start..start+N`, steps per seed |
| `--seed N` | runs one seed; a single seed skips the coverage gate |
| `--list [--json]` | lists the tests without running them |
| `--json` | prints one JSON array of results after all tests |
| `--root DIR` | reads every `use` from DIR |

| Exit | Means |
|---|---|
| `0` | every selected test gave what its `expect` says, **or no test block matched** |
| `1` | a test failed: an unexpected outcome, a coverage gate, or an error running the code |
| `2` | a wrong command line, a malformed `--entry-bin`/`--runtime-cmd`, or `--snapshot` (only for `spock cloud`) |
| `150` | a spec or `test` block error, or no `./spec` and no paths |

`spock test` on specs that have no `test` block prints `spock test: no matching `test`
blocks found` and exits `0`. Before 0.18, `spock test` was the old name of `spock check`;
a script that still runs it on a directory of models now checks nothing and passes. Gate CI
on `spock test --list --json` returning a non-empty array.

Each result is one line, `PASS  pool.spock::pool_drive  (20 runs, 62/s, actions 2/2, fields
2/2)`, with `[expected diverges -> diverges]` when the outcome isn't `ok`. A failure prints
the report `spock trace` prints, the shrunk length, and a command that runs the failing seed
again. Here a variant of the example's driver leaks a unit only when both are held, and the
test expects `ok`:

```text
FAIL  late_leak.spock::pool_leak  (1 run, 6/s, actions 2/2, fields 2/2) [diverges, shrunk 7 -> 3 step(s)]
  error: no behavior of two_slots matches line 4 of pool_leak#seed=0
  ...
  replay: spock test late_leak.spock --test pool_leak --local --seed 0 --steps 12
```

A sweep stops at its first failing seed. `--json` results have `passed`, `expected`,
`actual`, `seeds_run`, `failed_seed`, `original_steps` and `shrunk_steps` (drive),
`actions_covered`/`actions_total`, `fields_covered`/`fields_total`, `missing_actions`,
`missing_fields`, `replay` and `detail`. `--local` and `--cloud` are hidden flags: with a
saved `spock cloud` connection marked as the default, tests run there unless `--local` is
passed.

## `mode = drive`

spock starts the driver once and talks to it in JSON lines on stdin and stdout. This
exchange was recorded from the example, with `faults = { drop: 10 }`:

```text
-> {"faults":{"drop":10},"op":"reset","run":0,"seed":0}
<- {"state": {"free": 2, "held": 0}}
-> {"action":"State::release","args":[],"op":"step"}
<- {"outcome": "refused", "state": {"free": 2, "held": 0}}
-> {"op":"quit"}
```

- **`reset`** starts a run: build a new implementation and reply with its state. The faults
  come only here; the driver applies them. `{"error": ".."}` fails the test.
- **`step`** names the action with its type, `State::reserve`; match the part after `::`.
  `args` are the action's arguments after `self`, in the trace format.
- **The reply** is `{"outcome": .., "state": {..}}`, where `outcome` is `took` (the default),
  `refused` (the code rejected the step and its state must not change), or `unsupported`
  (spock drops that action with those arguments for the rest of the run, which can fail the
  coverage gate). `{"error": ".."}` to a step the model enables fails the test as `error`,
  not `diverges`; to a probe of a step it disables (below) it counts as a refusal. Upstream's
  Python helper answers an exception that way ([trace-validation.md](trace-validation.md#test-runner-packages)).
- **`saw`**, optional, lists states the code passed through during the call. Each must follow
  from the one before by one step of the model or none, and `state` from the last.
- **Report the code's state, not the model's.** Read it from the implementation. A driver
  that computes the next state from the spec passes whatever the code does.

spock checks each step as it goes:

- A state the model can't reach from the last one by that action: `diverges`.
- A `refused` step that the model enables in every state the run could be in:
  `refused_enabled`.
- **Disabled steps.** By default spock sends only enabled steps, so code that accepts a step
  it should reject is never caught. With `disabled_every = N`, about one step in N is a step
  the model disables; the driver must refuse it, and taking it diverges. A probe takes the
  place of a step, so `disabled_every = 1` sends only probes and covers no action.
- **Shrinking.** With `shrink = true`, spock replays shorter runs with `ddmin`, only steps the
  model enables, and keeps the shortest that fails the same way.

## `mode = dst`

The default. A persistent worker runs one seed per request:

```text
-> {"cmd":"run","entry":"..","seed":3,"steps":12,"faults":{"crash":20}}
<- {"state":{"free":2,"held":0}}
<- {"action":"State::reserve","state":{"free":1,"held":1}}
<- {"__spock_done":true}
```

The worker writes one trace line per step, in the format of
[trace-validation.md](trace-validation.md), and `{"__spock_done":true}` at the end of a
seed; `{"__spock_error":".."}` fails it. A program run with `exec` or `rust` must speak this
loop itself. For `python` and `js`, spock's built-in loop does it, and the entry defines
`run(ctx)` (JavaScript: exports `run` or `default`). In Python, `ctx` has `seed`, `steps`,
`faults` (a dict of the percentages), `rng` (`random.Random(seed)`), `int(bound)`,
`chance(pct)`, `advance(ms)` and `now()` (a counter, not a clock), and writes lines with
`init(state)`, `step(action, state, args=None)` and `observe(state)`. `observe` writes a line
with no action: one step of any action, or none.

- **Faults are percentages your code reads.** In native runtimes spock only passes them, and
  the simulation decides what a crash or a duplicate is. The example restarts its pool from
  a journal on `crash`, and delivers a request twice on `duplicate`.
- **`args` don't reach a Python entry** through the built-in loop (`sys.argv` holds only the
  entry's path). Use another entry file, or a fault, to switch a bug on.

### `runtime = wasm`

spock runs the `.wasm` file in its own deterministic WASI host (`spock x dst-wasm`; WASI
Preview 1 modules and Preview 2 components), so the guest needs no SDK:

- `SPOCK_SEED`, `SPOCK_STEPS` and `SPOCK_FAULTS` (JSON) are in the environment, and `args`
  are the guest's arguments.
- `random_get` is seeded, and the clocks are virtual: a sleep returns at once and moves
  them. The same seed gave the same lines twice in a row.
- The file system is virtual, with power loss, write errors and torn writes. The host's
  virtual network applies `drop`, `reorder` and `duplicate` itself; `crash` and `partition`
  are only passed to the guest.
- `/dev/spock_ctl` takes one JSON request per line: `ping`, `vfs.power_loss`,
  `vfs.inject_write_err`, `vfs.inject_torn_write`, `vfs.set_max_bytes`, `vfs.corrupt_file`,
  `vfs.stats`, `time.now`, `time.advance_ms`, `time.jump_wall_ms`, `net.partition`,
  `net.heal`, `net.set_faults`, `faults.chaos` (`low`, `medium`, `high`), `faults.clear`,
  `trace.enable|disable|read`, `snapshot.save|restore`. Upstream's skill text writes
  `time.advance`; the host answers that with `unknown ctl op`.
- In Rust, `spock_trace::dst` (with `default-features = false`) has `Rng::from_env()`,
  `Emitter::stdout()` (`init`, `step`), `Ctl::connect()` for `/dev/spock_ctl`, and
  `env_seed`/`env_steps`/`env_faults`. Each other language's kit, and its drive helper, is
  in [trace-validation.md](trace-validation.md#test-runner-packages); of those only the
  Python drive helper was run here.

## The Example

[examples/testing/](examples/testing/) has a two-slot pool model and three implementations:
a drive-mode driver (`driver/pool.py`), a dst simulation (`driver/pool_sim.py`) and a WASI
guest (`wasm/pool.rs`). It needs `python3`, and for the two `wasm` tests a Rust toolchain with
the `wasm32-wasip1` target:

```console
$ cd references/examples/testing
$ mkdir -p build && rustc --edition 2024 --target wasm32-wasip1 -O wasm/pool.rs -o build/pool.wasm
$ spock test pool.spock
PASS  pool.spock::pool_drive  (20 runs, 66/s, actions 2/2, fields 2/2)
PASS  pool.spock::pool_leak  (1 run, 3/s, actions 1/2, fields 2/2) [expected diverges -> diverges]
PASS  pool.spock::pool_overbook_unprobed  (20 runs, 63/s, actions 2/2, fields 2/2)
PASS  pool.spock::pool_overbook  (1 run, 3/s, actions 2/2, fields 2/2) [expected diverges -> diverges]
PASS  pool.spock::pool_dst  (20 seeds, 60/s, actions 2/2, fields 2/2)
PASS  pool.spock::pool_dst_duplicates  (1 seed, 3/s, actions 2/2, fields 2/2) [expected diverges -> diverges]
PASS  pool.spock::pool_wasm  (20 seeds, 1046/s, actions 2/2, fields 2/2)
PASS  pool.spock::pool_wasm_leak  (1 seed, 60/s, actions 1/2, fields 2/2) [expected diverges -> diverges]

spock test: 8 passed, 0 failed in 1.98s
```

Without the build, the two `wasm` tests fail with `failed to read build/pool.wasm`; run
`spock test pool.spock --runtime python` instead. `spock check pool.spock` checks the model
alone.

`pool_overbook_unprobed` is the lesson: its driver takes a unit when none is free, and it
passes, because the model never asks for that step. `pool_overbook`, the same driver with
`disabled_every = 2`, fails on its first seed. Each test that expects `diverges` is a
negative control: it shows that the check fails when the code is wrong.

## What a Pass Shows

- Every run that the seeds and steps produced matched the model, and with `coverage =
  strict` every leaf action and every non-ghost field was seen. Not every state, not every
  interleaving, and nothing about liveness.
- The check is only as good as the states the code reports. A line with no action, or a
  field left out, matches more behaviors: a dst `observe` after a bug that moves the state by
  exactly one legal step still matches.
- A test that passes with a bug switched on checks nothing about that bug. Keep a
  `..base;` test with the bug and `expect = diverges` for each failure you care about.
