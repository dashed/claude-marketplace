# Writing Effective TLA+ Specs for `statechart` (Agent Guide)

Practical playbook for writing accurate, bug-finding TLA+ specs from code (and avoiding false confidence).

## 1. Extract Variables, Writers, and Guard Provenance First

1. **Variable & writer inventory**: Put a comment at the top of `Spec.tla` listing every modeled variable, every code path that writes it, and which TLA+ action (or explicit omission) corresponds to each writer. Missing writers are the single most common reason a clean model misses a real production bug. Count as writers the external systems that publish fields on their own (a code host, a cloud API, a table another service writes), and give each field such a system can publish alone its own action, so the states a real adapter can observe between those updates exist in the model.
2. **Guard provenance across EVERY caller**: Before adding a guard conjunct `G` to an action, verify the enforcing runtime check (function + file/line or early return) across **every** entry point that can mutate that state.
   - If Caller A checks `G` and Caller B skips `G`, leave `G` **out** of the shared action (or split into two actions so Caller B's gap can fire).
   - If you suspect a precondition holds in practice without verified proof across all callers, isolate it as a positive `Assume_*` operator (`Assume_LeaseFresh == ...`), never hardcode it inline.
3. **Model non-atomic windows accurately**:
   - Whenever code performs `read state -> external I/O / unlock / retry / yield -> write state`, split those into separate TLA+ actions (`StartOp`, `CompleteOp`, `FailOp`).
   - Model crash / SIGTERM / timeout / lease expiry between steps explicitly when cleanup or exclusion relies on them.
   - Never assume monotonic clocks, DB rows, and in-memory maps agree in a single step unless a lock or transaction spans all three.
   - Ask what guarantees an atomic snapshot before one action writes several external fields, or one poll reads them: name the transaction, row, or single API call. If nothing does, write a step per field.

## 2. Independently Published Fields and the Adapter's View

A model and a test generator written from the same reading of a system can both change several fields in one step, and then neither has the states between them. [`notes/shared-blind-spots`](https://github.com/dashed/claude-marketplace/tree/master/notes/shared-blind-spots) is a worked example: a merge queue's adapter deleted a waiting request in the state between a parent's merge and the provider publishing the rebased child. The model and every generated trace passed, because both published those fields together.

1. **Separate facts from decisions.** Facts are the variables the environment writes; decisions are those the code under test writes. A flag the code computes, such as `blocked`, is a decision: model the facts it is derived from, and establish them without that code (the example composes two changes in both orders and compares the rebuilt index).
2. **Name each poll after its situation.** Write one action per situation that the facts alone put the adapter in (`PollMidRebase`, `PollReviewPending`, `PollBaseStale`), and have the recorded trace name each poll from the input the adapter was given, never from what it decided. Then the action names in the conforming traces say which in-between states the tests reached. `everystate conform` has no coverage gate; count those names yourself, or check the same runs with `spock trace --require-all-actions` (the `spock` skill).
3. **Record a witness for each in-between state that matters, and replay it at the adapter boundary.** Define a predicate per situation (`MidRebasePoll == ticket = "Waiting" /\ Situation = "MidRebase"`), run `--witness MidRebasePoll`, and drive the real adapter through the path with a poll **after every step**, then check the run with `everystate conform`. The adapter sees an in-between state only if it polls there: in the example, one poll at the end of the base-stale witness let the old adapter pass, and a poll after each step caught it.
4. **Compare the model's actions with the test generator's schedules.** List every step the generator always combines with another, never takes, or always takes in one order. Each one hides states that no generated test reaches, however many seeds run.
5. **Keep one trace that no generator wrote**: an order the real system was seen to take, from an incident or a production log.
6. **Give progress a positive rule and a mutation that refuses.** A safety rule holds for an adapter or scheduler that does nothing. Add a `~>` property that eligible work is taken, under `WF_vars` for the decider, and a mutation that refuses every eligible request, which must break it.
7. **Say what was verified where.** A TLC or everystate run covers every behavior of the model within its constants; `everystate conform` covers the runs it was given. In the hand-off, list the fairness and atomicity assumptions, and say for each whether the model, a trace, or nothing checked it.

## 3. Use `Assume_*` Sensitivity Reruns & Refusal Probes

`statechart` automatically discovers every first-order `Assume_*` operator defined in `Spec.tla` (zero-arity or parameterized like `Assume_CanUpgrade(p)`, excluding any overridden in `.cfg`):

- Keep `Assume_*` only in **positive guard position** (`Assume_X /\ ...`), never under negation (`~Assume_X`), so replacing `Assume_X <- TRUE` monotonically relaxes the spec.
- For every base-holding rule, `statechart` reruns TLC with each `Assume_*` relaxed individually (and jointly if two or more exist, bounded at `100,000` distinct states) and prints `## Assumptions` in `report.md`.
- **Refusal probe rule**: every item reported as `"Rule holds only under Assume_X"` is a hypothesis to test against real code (send the excluded action via test or repro). If the real code allows it, delete `Assume_X` and rerun — TLC will uncover the bug path.

## 4. Defeat Vacuous Passes (Never Trust an Instant Green Run)

1. **Deliberate mutation check**: Temporarily weaken the design (drop a guard or lock check) and verify the `INVARIANT` actually fails in `statechart`. An invariant that still passes when broken checks nothing.
2. **Check reachability with `--witness PRED`**: On clean runs, pass `--witness HappyPathDone` (e.g., `AllCommitted`, `JobCompleted`) so `report.md` proves your success state is actually reachable (not deadlocked behind an over-constrained `Init` or guard).
3. **Inspect `chart.mmd`**: Verify failure-handling states (`Failed`, `Retry`, `Expired`, `Cancelled`) actually appear in the reachable graph rather than being pruned silently.
4. **Watch out for initial-only `PROPERTY` rules**: Any `PROPERTY` mentioning only state variables (without `[]`, `<>`, or `~>`) is checked by TLC on `Init` only! Move state assertions to `INVARIANT`.

## 5. Safety (`INVARIANT`), Liveness (`PROPERTY`), & Deadlock Rules

- **Safety vs Liveness**:
  - Must hold at every reachable step (`NoTwoLeaders`, `BudgetNotNegative`) → `INVARIANT`.
  - Must eventually happen after an event (`RequestSent ~> ResponseWritten`) → `PROPERTY` plus fairness (`WF_vars(Respond)` under `SPECIFICATION Spec` in `.cfg`). Writing an eventual invariant breaks falsely between the trigger and the response step.
- **No `PROPERTY` under `SYMMETRY`**: TLC liveness checking is unsound under `SYMMETRY`. Put liveness checks in a dedicated config without `SYMMETRY` (using concrete small constants).
- **Name actions cleanly**: Write `Next == ActA \/ ActB \/ Done`, never inline anonymous disjunctions inside one `Next` definition unless split cleanly, so `chart.mmd` arrows carry real action names.
- **Handle terminal states intentionally**:
  - Keep deadlock checking enabled (default) and add an explicit self-loop `Done == TerminalCond /\ UNCHANGED vars` when healthy completion should halt safely without hiding unexpected mid-flight deadlocks.
  - Set `CHECK_DEADLOCK FALSE` only when halting anywhere is acceptable.

## 6. Common TLA+ Traps to Avoid

| Trap | Why it bites | Fix |
|---|---|---|
| Missing `UNCHANGED` variable | Leaves variable arbitrary in TLC (explodes state space + fake bugs) | Group `vars == <<a, b, c>>` and always end unchanged branches with `UNCHANGED vars` or explicit primes |
| `CONSTRAINT` past-boundary confusion | TLC checks invariants on the state crossing `CONSTRAINT`, doesn't explore it or report deadlocks there | Keep `CONSTRAINT` strictly above the interesting threshold (`count <= MAX + 1` instead of `count <= MAX` if testing boundary step) |
| Infinite/unbounded types in `Next` | Missing `TypeOK` or unbounded queue/counter never finishes | Bound sets/queues/counters tightly or add `CONSTRAINT` |
| Unsound `SYMMETRY` + `CHOOSE` | `CHOOSE x \in S : P(x)` breaks symmetry invariance | Never use `SYMMETRY` on a set passed to `CHOOSE` or asymmetric constants |
| Fix audited only on old spec | Newly read variable lacks writer/guard check | When modeling a proposed fix, re-read every writer and guard of any variable the fix newly reads |

## 7. Reference Specs (`tlaplus/Examples`)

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
