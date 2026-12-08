# Writing Effective `.spock` Specs & Proofs (Agent Guide)

Practical playbook for writing specs that catch real concurrency/logic bugs without vacuous passes or intractable solver queries.

## 1. Extract the Model From Code, Not Prose

1. **Inventory every state field and writer first.** Before writing actions, list every durable or shared state variable and every code path that mutates it. Unmodeled writers hide real bugs (pair with [`trace-validation.md`](trace-validation.md) so unmodeled transitions fail at runtime).
2. **Model actual atomicity boundaries.** Never merge read → yield/RPC/SQLite-retry → write into one atomic action unless a real lock or transaction spans all of it:
   - Split non-atomic sequences into separate `action` steps with a program counter (`type Pc = | Idle | Fetched | Writing | Done`).
   - Model stale leases, retries after timeout, and crash/restart recovery as explicit actions, not `require` exclusions.
3. **Never add an unverified `require`.** If you are not sure the code enforces a guard across every entry point, leave the action permissive: over-approximation causes false positives caught by trace replay; under-approximation silently hides real bugs.
4. **Use types to eliminate `TypeOK` boilerplate.** Put range bounds directly in struct/constructor types (`count: 0..=MAX`, `Map<Proc, 0..N>`) — `spock` automatically enforces every reachable state against declared ranges (`State.count: 0..=MAX`) before running user invariants.

## 2. Defeat Vacuous Passes With Mutation & Reachability Checks

A passing check or proof is worthless until you know the invariant can fail and the risky state is reachable:

1. **Mutation test every invariant.** Keep a failing variant alongside the fixed model using inheritance (`..fixed;`):

```rust
model fixed {
    type Worker = {w1, w2};
    init = State::init;
    next = State::next;
    invariants = [State::safe];
    deadlock = false;
}

model bug_missing_lock {
    ..fixed;
    const CHECK_LOCK = false;
    expect = invariant(State::safe);
}
```

Run `spock test` (or `spock check`, which grades the same way): the suite fails unless `bug_missing_lock` actually breaks `State::safe`. Keep bug models finite: `spock prove` never grades a counterexample to induction as an expected violation. Give a bug model only the rule it expects to break; a second temporal property left in `unchecked` fails the grade.
2. **Assert non-trivial reachability.** Temporarily add an inverted invariant (`fn never_commits(self) -> Bool { !(all r: RM { self.rm[r] == Committed }) }`) to verify the protocol can reach completion rather than deadlocking or getting stuck under overly tight guards.
3. **Guard against trivial `expect = ok` on traces.** In `spock trace` and `spock_trace`, always pair conformance checks with `--require-all-actions` / `--require-all-fields` (or `assert_diverges!` on negative tests) so omitting a field never silently passes.

## 3. Choose the Right Verification Mode

| Question | Mode | Why |
|---|---|---|
| Fast exploration / liveness / refinement on small sizes | `spock check` | Native machine-code search, checks liveness & temporal formulas |
| Extreme `Int` thresholds / machine arithmetic | `spock check --symbolic --depth N` | Unbounded Z3/cvc5 integer solving; model checked bounds, wraparound, or saturation explicitly |
| Proof across ALL sizes (`type RM;`, `const N: Int;`) | `spock prove` | Inductive proof via EPR + Z3/cvc5; decodes concrete CTIs |
| Rust implementation matches the spec | `spock_trace` / `spock trace` | Checks `tracing` / `log` / NDJSON runs line by line with coverage gates |

Remember: finite `spock check` treats `Int` as signed 64-bit integers and exits `150` on overflow; `--symbolic` and `spock prove` use **mathematical unbounded integers (`Int`)** and never overflow, wrap, or saturate automatically (`I64_MAX + 1` evaluates to `9_223_372_036_854_775_808`, not `-9_223_372_036_854_775_808`). Explicitly model the production code's exact integer semantics (checked bounds, modular wrapping helper, or saturating clamp helper — see [`proofs-and-symbolic.md`](proofs-and-symbolic.md)) before claiming overflow, wrapping, or saturation is verified.

## 4. Writing Strong Inductive Invariants (`spock prove`)

Safety invariants are rarely inductive by themselves — `P` holds on reachable states, yet an unreachable pre-state satisfying `P` can step into `!P`. Follow this CTI loop:

1. Start with `invariants = [State::safety]` (and `deadlock = false;`) and run `spock prove`.
2. Inspect the failing obligation (`failures[].kind` / `target`) and its bounded `--triage-depth N` result carefully — do **not** treat a bounded search miss as proof of unreachability or confuse a broken helper invariant with a production bug:
   - **Reachable safety violation (`safety_invariant` / `init_property` / `step_property` / `step_type` / `init_type` reachable)** → Real modeled bug; replay against code and fix the protocol/code/spec.
   - **Reachable inductive helper violation (`init_inductive` / `step_inductive` reachable while `invariants` hold)** → Your `inductive` helper predicate is false (too strong); fix or weaken `ind_inv` instead of altering production code.
   - **`triage: pre-state is unreachable within N steps`** → Bounded check only: reachability beyond `N` steps is **unresolved**, not proven impossible. Inspect `pre-state` semantically (or test higher `--triage-depth` / finite `spock check` / `--symbolic --depth > N`) before assuming it is unreachable.
   - **Confirmed unreachable CTI** → Add the missing structural fact to `fn ind_inv(self) -> Bool` in `inductive = [State::ind_inv]` (leaving `invariants = [State::safety]`).
3. Keep iterating (note that strengthening `ind_inv` with an overly strong assumption pushes deep `> N`-step counterexamples closer to `Init` until `--triage-depth` catches them).

Common inductive-strengthening archetypes:

- **Phase / control correlation**: when a process is in `Committed` or `Done`, assert earlier phases cannot co-exist (`all r: RM { self.rm[r] == Committed ==> all o: RM { self.rm[o] != Working } }`).
- **Message provenance**: if a message (`Commit`, `Grant(epoch)`) exists in `self.msgs`, assert the sender actually entered the state that emitted it (`Commit in self.msgs ==> self.tm_state == Done { committed: true }`).
- **Monotonicity & non-negativity**: open integer counters (`count >= 0`, `epoch <= current_epoch`) are unconstrained in arbitrary pre-states unless stated explicitly.
- **Disjoint ownership**: at most one worker holds a non-expired lease or lock token at the current epoch.

## 5. Keeping `spock prove` Fast & Decidable (Avoiding Exit `15` `unknown`)

- **Prefer quantifiers over unsupported set cardinalities.** On unbounded sets/maps in `spock prove`, `s.len() == 0`, `s.len() <= 1`, `s.len() == 1`, and `s.len() >= 2` are supported directly. For quorum or general reasoning, express uniqueness/intersection with `all` / `exists` quantifiers instead of arithmetic on `.len()`.
- **Split long conjunctions into small named helpers** (`inductive = [State::inv_phase, State::inv_msgs, State::inv_owner]`) so obligations run cleanly in parallel and a failed obligation points straight to the weak conjunct.
- **Minimize nonlinear arithmetic (`*`, `/`, `%` by non-constant variables)** in `inductive` formulas — linear arithmetic + arrays + equality (EPR/SMT) solves in milliseconds; modulo over an unbound `N` (`(p + N - 1) % N`) may need helper invariants or larger `--timeout`.
- **Inspect stubborn obligations** with `spock prove spec.spock --dump-smt` or try `--solver cvc5`.
- **Remember unchecked rules**: `spock prove` skips `deadlock` and temporal `properties` (liveness, branching, past, probability), reporting them in `unchecked`; keep `deadlock = false;` in proof models and verify deadlock + liveness on finite instances with `spock check`.

## 6. Model Hygiene Checklist Before Trusting Results

- [ ] Every action sets every changed field explicitly (`Self { ..self, ... }`) and splits non-atomic steps.
- [ ] Every terminal model declares either `terminal = State::is_done;` (so unexpected deadlocks still fail) or `deadlock = false;`.
- [ ] Temporal properties never share a model with `symmetry` or `view` (check safety with symmetry, liveness without it).
- [ ] Every model with `expect = ok` has a companion bug variant (`expect = invariant(...)`) in the same `.spock` file run by `spock test`.
- [ ] Any spec modeling production Rust code has at least one `spock_trace` or `spock trace` test with `--require-all-actions` / `--require-all-fields`.

## 7. Reference Specs (`leostera/spock/specs` & `tlaplus/Examples`)

A curated, locally verified runnable subset (`18/18` passing models, including `tcommit_unbounded.spock` for `spock prove`) is bundled right here in [`examples/README.md`](examples/README.md).

For the full upstream corpus (132 specs on `main`, including `recovery_choices.spock` for branching, `shipping_history.spock` for past, `retrying_delivery.spock` for probability and `packet_sequence.spock` for fixed-width integers) alongside its TLA+ counterparts, compare [leostera/spock/specs](https://github.com/leostera/spock/tree/main/specs) with [tlaplus/Examples](https://github.com/tlaplus/Examples) as a side-by-side Rosetta Stone for translating TLA+ models into typed `.spock`:

| `.spock` spec (`leostera/spock/specs`) | Concepts demonstrated |
|---|---|
| `two_phase.spock`, `tcommit.spock` | `refines` refinement checking, message sets, and unbounded `spock prove` |
| `paxos.spock`, `multi_paxos.spock` | Typed structs/enums, quorums, and inductive invariants |
| `ewd840.spock`, `ewd998.spock` | Ring/termination detection and `symmetry` |
| `simple_allocator.spock`, `scheduling_allocator.spock`, `allocator_implementation.spock` | Layered refinement and fairness/liveness properties |
| `disruptor_mpmc.spock`, `bakery.spock`, `chang_roberts.spock`, `lamport_mutex.spock` | Lock-free ring buffers and mutual-exclusion protocols |
