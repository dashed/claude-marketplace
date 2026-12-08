# Native Engine (`everystate`), Simulation, & Conformance

Reference for running `statechart` with native `everystate`, random simulation on huge specs, and JSONL trace conformance (`everystate --help`, `everystate conform -help`, [everystate's `CONFORMANCE.md`](https://github.com/mattzcarey/everystate/blob/main/CONFORMANCE.md)).

## 1. Engine Selection in `statechart` (`--engine`)

`statechart.py` runs both SANY XML parsing (`tla2sany.xml.XMLExporter`) and model checks through the selected runner:

| `--engine` value | Resolution order | Notes |
|---|---|---|
| `auto` (default) | 1. Native `everystate` (`EVERYSTATE` env var or `everystate` on `PATH` where `everystate java -version` exits `0`) → 2. `TLA2TOOLS` env var (with `JAVA` or `java`) → 3. `mise` Java + `tla2tools.jar` | Prefers native `everystate` first whenever available; falls back to Java TLC (`TLA2TOOLS`, then `mise`) |
| `everystate` | Requires `EVERYSTATE` or `everystate` on `PATH` supporting `java -version` shim | Exits `2` if only WASM/missing binary is found; eliminates JVM startup (~10x+ faster on sub-second models) |
| `tlc` | `TLA2TOOLS` (with `JAVA` or `java`) → `mise` | Forces Java TLC even when `everystate` is installed |

## 2. Verified Parity & Known Differences vs Java TLC

The native Rust engine (`everystate 0.4.6`) passes **33 of 33** `statechart` corpus charts & reports byte-for-byte (apart from the report naming `everystate` where it would say `TLC`), **122 of 122** `tlaplus/Examples` <= 5s specs, and **389 of 414** TLC `test-model` specs. Known differences when comparing raw tool output:

- **Periodic liveness intervals**: under default `-lncheck default`, TLC checks periodically by wall-clock timers while `everystate` checks at 65,536 states and every 4x growth (pass `-lncheck final` to both if comparing exact violation traces/counts on partial liveness runs).
- **Counterexamples for rules that must hold in the end** (`~>`, `<>`): both engines report a run that ends in a loop, but they can pick a different loop, so the path, its length, and the states the chart marks as repeating can differ. Both runs break the rule. On `notes/statechart/lifecycle/CommandRun.tla`, TLC's paths have 4 and 6 steps and everystate's have 3 and 5, and the everystate chart has one more self-loop arrow. The report names the engine that checked (`TLC reached …` or `everystate reached …`), so compare reports only when they name the same one.
- **Liveness message phrasing**: `everystate` prints `"Temporal properties were violated."` (TLC 2.19 style) rather than listing property names inline.
- **`RandomElement` / `Randomization`**: uses a different PRNG than Java TLC.
- **`TLCExt!Trace` in primes/constraints & `POSTCONDITION FALSE`**: minor edge differences (see `CONFORMANCE.md`); avoid constant `POSTCONDITION FALSE`.

## 3. Random Simulation (`everystate -simulate`)

When even `SpecChart` / `--chart-budget` cannot cover the state space exhaustively (deep protocols, large sets), sample random behaviors directly with native `everystate`:

```sh
everystate -simulate num=100 -depth 50 Spec.tla
everystate -simulate num=20,file=trace_out -seed 42 -json Spec.tla
```

Key flags:
- `-simulate num=N[,file=PREFIX]`: run `N` random traces (without `num=N`, runs until an error or interrupted; with `-json`, defaults to `1000`).
- `-depth N`: max trace length (default `100`).
- `-seed N` / `-aril N`: reproduce exact random choices across runs.
- `-workers N|auto`: multi-threaded exhaustive or simulation checks (canonical results independent of worker count).

## 4. Automated Trace Conformance (`everystate conform`)

Verify real system execution logs (NDJSON or JSON array) against an existing `Spec.tla` + `Spec.cfg`:

```sh
everystate conform -behavior -hidden 1 -stutter -trace run.jsonl Spec.tla
```

### NDJSON Observation Schema
Each line is a JSON object (all fields optional; extra metadata keys ignored):

```json
{"state": {"x": 0, "y": 0}}
{"action": "StepX", "params": [1], "state": {"x": 1, "y": 0}}
{"state": {"x": 1, "y": 1}}
```

- `action`: TLA+ action name (omit to allow any action, or stutter with `-stutter`).
- `params`: action arguments as a JSON array or named object.
- `state`: observed TLA+ variables after the step (omitted variables remain unconstrained). Partial record/function matching uses a trailing `"..."` sentinel key: `{"k": 1, "...": 0}`.
- Every `INVARIANT` and safety/action `PROPERTY` (`[][A]_v`) in `Spec.cfg` is checked along the trace (liveness/fairness formulas are skipped because traces are finite).

### Flags & Exit Codes

| Flag | Purpose |
|---|---|
| `-config FILE` | Custom `.cfg` path (default `SPEC.cfg`) |
| `-hidden N` | Allow up to `N` unlogged spec steps between adjacent observations (default `0`) |
| `-stutter` | Permit an observation with no `"action"` to match an unchanged state |
| `-behavior` | Print a full reconstructed TLA+ witness behavior on conformance |
| `-limit N` | Abort (`exit 22`) if candidate consistent states exceed `N` (default `100000`) |
| `-noconstraints` | Ignore `CONSTRAINT` / `ACTION_CONSTRAINT` during trace replay |
| `-json` | Emit single JSON result object |

Exit codes: `0` conforms, `20` does not conform (prints failing line + closest allowed step), `21` unreadable/malformed trace, `22` candidate limit exceeded, `10` assumption violated, `12` invariant violated, `13` step property violated, `150`/`151`/`255` parse/config/evaluation error.

**When to prefer `spock_trace` instead**: `everystate conform` does not ship an in-process Rust `tracing::Layer` / `log::Logger` collector or CLI coverage gates (`--require-all-actions`, `--require-all-fields`, `--max-stutters`). When validating Rust tests continuously without exporting external JSONL files, use the `spock` skill (`spock_trace`).
