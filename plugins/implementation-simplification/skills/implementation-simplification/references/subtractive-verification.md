# Subtractive Verification with `statechart` & `spock`

Do not guess whether a guard, state variable, lock, branch, or phase is safe to delete. Use **`statechart`** to surface what may be unnecessary, and **`spock`** to formally prove deletions preserve intended behavior — while choosing the cheapest technique that honestly establishes safety.

## 1. Cheapest Sufficient Verification Ladder

Apply verification proportional to the risk of the mechanism being deleted (Early Exit before over-modeling):

| Level | When to use | Minimum required proof | Do **NOT** skip |
|---|---|---|---|
| **0 — Compiler / Static** | Unused private helpers, unreachable arms flagged by typechecker, pure dead locals | Clean compile + lint (`ruff`/`clippy`/`tsc`) + existing tests pass | Public API export grep across workspace / callers |
| **1 — Local Differential** | Consolidating pure functions, inlining shallow wrappers, removing duplicate formatting/math logic | Property / differential test (`old(x) == new(x)`) + unit boundary tests | Testing edge inputs (empty, zero, boundary values, errors) |
| **2 — Statechart Discovery + Finite Refinement** | Stateful modules with ≤ small finite bounds, collapsible phases, suspicious `if` guards across handlers | `statechart` `Assume_*` sweep + `--witness` reachability + `spock` `refines` & deadlock/liveness check | Boundary & fault provenance audit (`Assume_*` outside-caller check) |
| **3 — Full Subtractive Proof** | Defensive guards, shadow state, locks, coordination/recovery logic claimed redundant across arbitrary sizes or thresholds | **3-Part Redundancy Proof**: (1) reachability witness, (2) `spock prove` implication/safety (or `--symbolic`), (3) boundary audit + **negative control** + trace conformance | Machine-int overflow modeling (`Int` in Spock is unbounded!) + live test rerun |

## 2. Discovering Simplification Targets with `statechart`

When a stateful component has accumulated checks over time, run `statechart` in a scratch directory outside the repo to surface redundant machinery systematically:

1. **Tag defensive guards with `Assume_*`:** Place candidate defensive guards in positive guard position inside actions:
   ```tla
   Complete(w, j) ==
     /\ <<w, j>> \in running
     /\ Assume_GuardNotDone(j)      \* j \notin done
     /\ Assume_GuardActiveShadow(j) \* j \in active_jobs
     /\ ...
   ```
   `statechart` automatically re-checks every holding invariant with each `Assume_*` relaxed to `TRUE` (individually and combined) under `## Assumptions`.
   - If relaxing `Assume_GuardX` **preserves every rule**: `GuardX` is a strong candidate for deletion — verify non-vacuity and boundary provenance next.
   - If relaxing `Assume_GuardX` **breaks an invariant** (e.g., `OneJobPerWorker holds only under Assume_GuardWorkerIdle`): keep the guard (or redesign the boundary via `abstraction-discovery` if callers shouldn't manage it manually).
2. **Probe suspiciously quiet branches with `--witness PRED`:** Before deleting an "unreachable" recovery branch or phase, pass `--witness PRED` (where `PRED` characterizes entering that branch) or add a deliberately violated reachability invariant. No witness in a faithful model is evidence — combined with a boundary check — that the branch is dead.
3. **Compare before vs after state counts honestly:** Model the simplified design alongside the baseline using the *same* `Spec.cfg` properties and *without* masking differences in `view.py`. Elimination of shadow state or intermediate phases should reduce distinct raw states or transition branches, not just diagram labels.

## 3. Spock's 3-Part Redundancy Proof

A surviving mutation in finite tests proves only that those specific traces didn't trigger the guard. Before deleting non-trivial safety checks, shadow state, or coordination in Stage 3, establish all three parts in `.spock`:

### Part 1 — Reachability Witness (Non-Vacuity)

Prove the action or branch you are simplifying actually fires, and with non-trivial state:

```rust
fn never_completed(self) -> Bool {
    self.done == {}
}

model witness_complete_reachable {
    ..base_model;
    invariants = [State::never_completed];
    expect = invariant(State::never_completed); // MUST fail to prove reachability
}
```

If this model passes instead of hitting `invariant(...)`, your spec is vacuous — fix the model before deleting anything.

### Part 2 — Guard Implication & Simplified Refinement (`spock`)

Establish equivalence / safety using both **direct implication** and **ablation toggles**:

- **Direct guard implication (unbounded where possible):** Write an invariant asserting that whenever an action's real precondition holds, the candidate guard is already `true`:
  ```rust
  fn g1_implied_at_complete(self) -> Bool {
      all w: Worker, j: Job { ((w, j) in self.running) ==> !(j in self.done) }
  }
  ```
  Prove it via `spock prove` in pure relational EPR (`Set<T>`, `Set<(A, B)>`, `Option<T>`) so the claim holds for **arbitrary domain sizes** rather than just small constants.
  - **Symbolic integer checks (`spock check --symbolic --depth N`):** When guards involve numeric bounds (`count < cap`, offsets, timeouts), remember Spock `Int` is **mathematical unbounded `Int`** — explicitly model production wraparound, saturation, or checked bounds before claiming numeric guards are redundant.
  - **4-Outcome CTI Triage:** When `spock prove` returns a CTI, classify it accurately: (1) reachable violation (guard is needed!), (2) reachable CTI excluded only because `inductive` needs a helper lemma (e.g. `shadow_matches_running`), (3) `unreachable within N steps` (unresolved past `--triage-depth`, NOT proven dead), or (4) genuinely unreachable state.
- **Toggle ablation + Refinement (`refines`):** Gate every mechanism to delete behind boolean constants (`const KEEP_SHADOW: Bool; const KEEP_G1: Bool;`):
  - Define an intended contract spec (`dispatch_contract::main`, omitting deleted internal fields) and verify the simplified model with `KEEP_* = false` satisfies `refines = [contract::main via State::as_contract]`.
  - Verify `spock prove` on the simplified model **after** dropping any invariants that referenced deleted shadow fields.
  - Check deadlock and `Temporal` properties explicitly on finite models **without `symmetry`** (`spock prove` and `--symbolic` skip deadlock and liveness).

### Part 3 — Boundary & Fault Provenance Audit

Formal models prove properties **under the modeled transitions**. Before deleting a guard, explicitly audit every boundary omitted from the spec:

- [ ] **Untrusted / public callers:** Can any external module, crate consumer, or RPC handler call this function bypassing the private preconditions modeled in `Next`? (If yes: keep the check or make the entry point private/unforgeable via `abstraction-discovery`.)
- [ ] **Serialization & persistence:** Could stale on-disk records, older schema versions, or corrupted wire inputs enter without passing normal constructors?
- [ ] **FFI / `unsafe` / signals:** Can C callbacks, signal handlers, or re-entrancy mutate shared state outside lock discipline?
- [ ] **Crashes, partial IO, lock poisoning, & clock skew:** Does recovery/cleanup depend on a defensive check after a panic or partial write?
- [ ] **Performance cache vs derived state:** Is a "redundant" shadow field actually an $O(1)$ index on a hot path where recomputing from source state changes asymptotic complexity?

## 4. Mandatory Negative Control & Runtime Binding

1. **Mandatory Negative Control:** Every `spock` simplification suite must include at least one `expect = invariant(...)` model that deletes a **load-bearing** guard/lock and confirms verification immediately turns red. This proves your invariants actually constrain safety rather than passing tautologically.
2. **Bind simplified code back to the contract:** After Stage 4 deletion, keep concrete checks anchored in production tests:
   - Delete tests that only existed to assert removed internal fields or test-only seams (`test-audit`).
   - Emit structured transition traces from the simplified code and validate against the simplified contract spec using `spock_trace` (`--require-all-actions --require-all-fields` plus `assert_diverges!`) or `everystate conform -trace run.jsonl Spec.tla`.
