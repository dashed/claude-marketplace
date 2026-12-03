# Writing Effective TLA+ Specs for `statechart` (Agent Guide)

Practical playbook for writing accurate, bug-finding TLA+ specs from code (and avoiding false confidence).

## 1. Extract Variables, Writers, and Guard Provenance First

1. **Variable & writer inventory**: Put a comment at the top of `Spec.tla` listing every modeled variable, every code path that writes it, and which TLA+ action (or explicit omission) corresponds to each writer. Missing writers are the single most common reason a clean model misses a real production bug.
2. **Guard provenance across EVERY caller**: Before adding a guard conjunct `G` to an action, verify the enforcing runtime check (function + file/line or early return) across **every** entry point that can mutate that state.
   - If Caller A checks `G` and Caller B skips `G`, leave `G` **out** of the shared action (or split into two actions so Caller B's gap can fire).
   - If you suspect a precondition holds in practice without verified proof across all callers, isolate it as a positive `Assume_*` operator (`Assume_LeaseFresh == ...`), never hardcode it inline.
3. **Model non-atomic windows accurately**:
   - Whenever code performs `read state -> external I/O / unlock / retry / yield -> write state`, split those into separate TLA+ actions (`StartOp`, `CompleteOp`, `FailOp`).
   - Model crash / SIGTERM / timeout / lease expiry between steps explicitly when cleanup or exclusion relies on them.
   - Never assume monotonic clocks, DB rows, and in-memory maps agree in a single step unless a lock or transaction spans all three.

## 2. Use `Assume_*` Sensitivity Reruns & Refusal Probes

`statechart` automatically discovers every first-order `Assume_*` operator defined in `Spec.tla` (zero-arity or parameterized like `Assume_CanUpgrade(p)`, excluding any overridden in `.cfg`):

- Keep `Assume_*` only in **positive guard position** (`Assume_X /\ ...`), never under negation (`~Assume_X`), so replacing `Assume_X <- TRUE` monotonically relaxes the spec.
- For every base-holding rule, `statechart` reruns TLC with each `Assume_*` relaxed individually (and jointly if two or more exist, bounded at `100,000` distinct states) and prints `## Assumptions` in `report.md`.
- **Refusal probe rule**: every item reported as `"Rule holds only under Assume_X"` is a hypothesis to test against real code (send the excluded action via test or repro). If the real code allows it, delete `Assume_X` and rerun — TLC will uncover the bug path.

## 3. Defeat Vacuous Passes (Never Trust an Instant Green Run)

1. **Deliberate mutation check**: Temporarily weaken the design (drop a guard or lock check) and verify the `INVARIANT` actually fails in `statechart`. An invariant that still passes when broken checks nothing.
2. **Check reachability with `--witness PRED`**: On clean runs, pass `--witness HappyPathDone` (e.g., `AllCommitted`, `JobCompleted`) so `report.md` proves your success state is actually reachable (not deadlocked behind an over-constrained `Init` or guard).
3. **Inspect `chart.mmd`**: Verify failure-handling states (`Failed`, `Retry`, `Expired`, `Cancelled`) actually appear in the reachable graph rather than being pruned silently.
4. **Watch out for initial-only `PROPERTY` rules**: Any `PROPERTY` mentioning only state variables (without `[]`, `<>`, or `~>`) is checked by TLC on `Init` only! Move state assertions to `INVARIANT`.

## 4. Safety (`INVARIANT`), Liveness (`PROPERTY`), & Deadlock Rules

- **Safety vs Liveness**:
  - Must hold at every reachable step (`NoTwoLeaders`, `BudgetNotNegative`) → `INVARIANT`.
  - Must eventually happen after an event (`RequestSent ~> ResponseWritten`) → `PROPERTY` plus fairness (`WF_vars(Respond)` under `SPECIFICATION Spec` in `.cfg`). Writing an eventual invariant breaks falsely between the trigger and the response step.
- **No `PROPERTY` under `SYMMETRY`**: TLC liveness checking is unsound under `SYMMETRY`. Put liveness checks in a dedicated config without `SYMMETRY` (using concrete small constants).
- **Name actions cleanly**: Write `Next == ActA \/ ActB \/ Done`, never inline anonymous disjunctions inside one `Next` definition unless split cleanly, so `chart.mmd` arrows carry real action names.
- **Handle terminal states intentionally**:
  - Keep deadlock checking enabled (default) and add an explicit self-loop `Done == TerminalCond /\ UNCHANGED vars` when healthy completion should halt safely without hiding unexpected mid-flight deadlocks.
  - Set `CHECK_DEADLOCK FALSE` only when halting anywhere is acceptable.

## 5. Common TLA+ Traps to Avoid

| Trap | Why it bites | Fix |
|---|---|---|
| Missing `UNCHANGED` variable | Leaves variable arbitrary in TLC (explodes state space + fake bugs) | Group `vars == <<a, b, c>>` and always end unchanged branches with `UNCHANGED vars` or explicit primes |
| `CONSTRAINT` past-boundary confusion | TLC checks invariants on the state crossing `CONSTRAINT`, doesn't explore it or report deadlocks there | Keep `CONSTRAINT` strictly above the interesting threshold (`count <= MAX + 1` instead of `count <= MAX` if testing boundary step) |
| Infinite/unbounded types in `Next` | Missing `TypeOK` or unbounded queue/counter never finishes | Bound sets/queues/counters tightly or add `CONSTRAINT` |
| Unsound `SYMMETRY` + `CHOOSE` | `CHOOSE x \in S : P(x)` breaks symmetry invariance | Never use `SYMMETRY` on a set passed to `CHOOSE` or asymmetric constants |
| Fix audited only on old spec | Newly read variable lacks writer/guard check | When modeling a proposed fix, re-read every writer and guard of any variable the fix newly reads |

## 6. Reference Specs (`tlaplus/Examples`)

A curated subset (`11/11` models verified live with both `everystate` and `statechart.py --engine everystate`) is bundled right here in [`examples/README.md`](examples/README.md).

For the broader upstream library of idiomatic TLA+ modeling patterns, consult [tlaplus/Examples](https://github.com/tlaplus/Examples) (`specifications/`):

| Spec directory | Patterns demonstrated |
|---|---|
| `transaction_commit` / `TwoPhase` | Refinement mapping, coordinator/participant message sets, clean safety invariants |
| `allocator` (`SimpleAllocator`, `SchedulingAllocator`, `AllocatorImplementation`) | Resource scheduling, weak/strong fairness (`WF`/`SF`), liveness properties |
| `ewd840` / `ewd998` | Distributed termination detection and structured invariants |
| `Paxos` / `MultiPaxos` | Quorum consensus, monotonic ballots, message-set modeling |
| `TeachingConcurrency` | Splitting non-atomic read/write steps cleanly with program counters (`pc`) |

When adapting `tlaplus/Examples` models into readable `statechart` diagrams, scale down `.cfg` constants (or pair a full `Spec.cfg` with the two-config pattern / `--chart-budget`).
