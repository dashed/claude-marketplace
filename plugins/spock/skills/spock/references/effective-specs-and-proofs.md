# Writing Effective `.spock` Specs & Proofs (Agent Guide)

Practical playbook for writing specs that catch real concurrency/logic bugs without vacuous passes or intractable solver queries.

Contents: 1. Extract the model from code · 2. Model what doesn't look like state (and check a
rule for every input) · 3. Defeat vacuous passes · 4. Facts, decisions, and the generator's
blind spots · 5. Choose the verification mode · 6. Inductive invariants · 7. Keeping
`spock prove` fast · 8. Model hygiene checklist · 9. Reference specs

## 1. Extract the Model From Code, Not Prose

1. **Inventory every state field and writer first.** Before writing actions, list every durable or shared state variable and every code path that mutates it. Unmodeled writers hide real bugs (pair with [`trace-validation.md`](trace-validation.md) so unmodeled transitions fail at runtime).
2. **Model actual atomicity boundaries.** Never merge read → yield/RPC/SQLite-retry → write into one atomic action unless a real lock or transaction spans all of it:
   - Split non-atomic sequences into separate `action` steps with a program counter (`type Pc = | Idle | Fetched | Writing | Done`).
   - Model stale leases, retries after timeout, and crash/restart recovery as explicit actions, not `require` exclusions.
3. **Never add an unverified `require`.** If you are not sure the code enforces a guard across every entry point, leave the action permissive: over-approximation causes false positives caught by trace replay; under-approximation silently hides real bugs.
4. **Use types to eliminate `TypeOK` boilerplate.** Put range bounds directly in struct/constructor types (`count: 0..=MAX`, `Map<Proc, 0..N>`) — `spock` automatically enforces every reachable state against declared ranges (`State.count: 0..=MAX`) before running user invariants.

## 2. Model What Doesn't Look Like State

A spec's state need not be a variable the code has. Many problems worth a model have none:

| What the code has | What the model's state is |
|---|---|
| Requests that interleave, locks taken in a different order, a retry that arrives after the reply | where each process is: a program counter per process (`Map<Proc, Pc>`) |
| Crashes, restarts, timeouts, a write that stops halfway | the same state, with one more action for each failure |
| A dependency that may fail (a store, a network, a disk) and that the code reaches through an interface | a `trait` with an implementation that never fails and one for each failure, and the state's field `any Trait`: every model is checked once per implementation ([`traits-and-composition.md`](traits-and-composition.md)) |
| Messages that are lost, duplicated, reordered or delayed | the messages in flight, a `Set` or a `Seq`, with an action for each fault |
| A deploy: old and new code that run at once, a migration that runs twice, a queue of work in the old format | a version per process or per item, and the migration as an action that can repeat |
| A product or UI flow: sign-up, checkout, an approval chain | a status per user or per item |
| Money, fees, rates or quorums that are fractions | a `Rational` field (`Rational::new(2, 3)`), exact, in place of a numerator and a denominator; a float only to show what the hardware's rounding does |
| A total or a history that only a rule needs (everything deposited, every message sent) | a ghost field, `#total`, which no guard may read and no trace has to log |

Some questions need no steps at all:

- **A rule for every input**, below: a permission matrix, a pricing table, the combinations
  of a set of feature flags.
- **One rule implies another:** prove that one guard implies another, so the second is
  redundant (the `implementation-simplification` skill's method).
- **Two designs permit the same behavior:** `refines`, in
  [`refinement-and-liveness.md`](refinement-and-liveness.md).

Don't translate a pure function into spock to test it. A test of every input checks the real
code, with no second copy to drift from it. A spec of a rule earns its place when the rule
exists only as a design or a table, before there is code, or as one guard of a larger model.

### Check a Rule for Every Input

A model whose `next` never takes a step checks its invariants on each initial state, so make
`init` give one initial state per input:

```rust
// Who may delete a document: a rule with no steps, checked for every input.

const OWNER_MAY_DELETE_ARCHIVED: Bool;

type Role = | Viewer | Editor | Owner

struct Case {
    role: Role,
    archived: Bool,
    shared: Bool,
}

fn may_delete(c: Case) -> Bool {
    match c.role {
        Owner => OWNER_MAY_DELETE_ARCHIVED || !c.archived,
        Editor => !c.archived && !c.shared,
        Viewer => false,
    }
}

impl Case {
    // One initial state for each input.
    action init() -> Case {
        let role = one_of({Viewer, Editor, Owner});
        let archived = one_of({false, true});
        let shared = one_of({false, true});
        Case { role, archived, shared }
    }

    // No steps: the rule is checked on each initial state.
    action next(self) -> Case {
        require false;
        self
    }

    // An archived document is never deleted.
    fn archived_is_kept(self) -> Bool {
        self.archived ==> !may_delete(self)
    }
}

model all_inputs {
    const OWNER_MAY_DELETE_ARCHIVED = false;
    init = Case::init;
    next = Case::next;
    invariants = [Case::archived_is_kept];
    deadlock = false;
}

model owner_override {
    ..all_inputs;
    const OWNER_MAY_DELETE_ARCHIVED = true;
    expect = invariant(Case::archived_is_kept);
}
```

`spock check` passes both models in hundredths of a second: `all_inputs` holds on all 12
inputs, and `owner_override` breaks the rule at `role = Owner`, `archived = true`, as its
`expect` says. Without `deadlock = false;`, the first input is reported as a deadlock,
since no input has a step. `spock lint` reports `dead-action` for `Case::next`, which is
right here: the model takes no step on purpose.
For more inputs, add a `one_of` per field; the check visits each combination once.

## 3. Defeat Vacuous Passes With Mutation & Reachability Checks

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

Run `spock check`, not `spock test`: since 0.18 `spock test` runs `test` blocks against real code, and on a file with none it prints ``no matching `test` blocks found`` and exits 0 without checking a model. The suite fails unless `bug_missing_lock` actually breaks `State::safe`. Keep bug models finite: `spock prove` never grades a counterexample to induction as an expected violation. Give a bug model only the rule it expects to break; a second temporal property left in `unchecked` fails the grade.
2. **Assert non-trivial reachability.** Temporarily add an inverted invariant (`fn never_commits(self) -> Bool { !(all r: RM { self.rm[r] == Committed }) }`) to verify the protocol can reach completion rather than deadlocking or getting stuck under overly tight guards.
3. **Guard against trivial `expect = ok` on traces.** In `spock trace` and `spock_trace`, always pair conformance checks with `--require-all-actions` / `--require-all-fields` (or `assert_diverges!` on negative tests) so omitting a field never silently passes.
4. **Run `spock lint`** (0.18) on the spec. It searches each model's reachable states and reports:
   - `dead-action` (warning): an action of `next` that no reachable state takes, so the invariants never see its steps;
   - `dead-arm` (warning, or a note when another model of the file takes the arm): an arm of an `if` or a `match` in `next` that no reachable state takes;
   - `redundant-guard` (note): a `require` that never alone refuses its action, checked by removing it and comparing every model's answer, states and transitions;
   - `symmetry-undeclared`, `symmetry-inert` and `symmetry-choose`: atoms that a `symmetry` could merge (`--measure N` checks the model with and without it, stopped at `N` states, and compares), a `symmetry` over a type with one atom, and a `choose` that breaks the model's symmetry.

   Each finding gives a `fix` and a way to `verify` it (`-v` prints the details). Lint doesn't find an invariant that can't fail: a model whose invariant is `self.n >= 0 || self.n < 0` lints with no finding about it, so keep the mutation step above. It exits 0 even when it reports warnings, so read the summary line (`1 model: 0 clean, 2 warnings, 2 notes`). `--no-search` keeps only the findings that need no search, and `--max-distinct N` (default 1,000,000) bounds the searches.

   A warning means no model of the linted file takes the step, which isn't always a gap. In this repository's `notes/`, all 18 warnings over five specs were one of these: (a) a `dead-action` in a model whose constant switches the action off on purpose, such as a liveness model that assumes renders succeed, while a sibling model takes it; (b) a step that only a bug model reaches, after the state where its search stops at the first violation; (c) an arm that only another file's model takes: `traced.spock` imports `lifecycle.spock` with a constant set, so linting the directory warns on lifecycle's lines that lifecycle's own bug model takes, while linting `lifecycle.spock` alone gives notes; (d) the `None` arm of a `require let Some(c) = self.candidate;` that never refuses. For (d), write the fact that makes it safe as an invariant (`self.stage == Verify ==> self.candidate != None`) or make the field non-optional.

   Make lint confirm the kind before you set a warning aside. For (a), the sibling's report has no warning for that action. For (b), lint a copy whose bug model has `invariants = []` and no `expect`, so its search runs to the end: the warning becomes a `dead-arm` note naming the bug model. That happened for both such warnings here (`mermaid_queue.spock`, `engine_routing.spock`), and in a two-state spec whose arm runs only after its bug model's violation. For (c), lint the imported file alone. A warning that survives its check is a step that no model takes.

## 4. Facts, Decisions, and the Generator's Blind Spots

A model and a test generator written from the same reading of a system can leave out the same
behavior. Then every rule holds, every generated test conforms, and the bug is in a state that
neither one has. [`notes/shared-blind-spots`](https://github.com/dashed/claude-marketplace/tree/master/notes/shared-blind-spots)
is a worked example that runs in 2 seconds: a merge queue's adapter deleted a waiting request
between two updates that its provider published separately, and a generator that published
them together never showed that state.

1. **Split the fields into facts and decisions.** Facts are what the environment writes: a
   provider, a clock, a person. Decisions are what the code under test writes. When the
   environment can publish two fields separately, give each its own action, so the states
   between them exist. Before one action writes several fields, name what makes them change
   at once (one row in one transaction, one commit), and whether the code reads them in one
   snapshot.
2. **Don't take a derived flag as a fact.** A model that is given `blocked = true` by the
   classifier under test can't tell whether `blocked` is right. Model the facts it is derived
   from, and establish them another way. The example finds which changes truly conflict by
   composing both orders of two changes and rebuilding the generated index each time; the
   scheduler's choice is then checked against the facts, not against itself.
3. **Name a decision after its situation.** When the code under test makes one call (a poll,
   a tick), write an action for each situation that the facts alone put it in
   (`poll_mid_rebase`, `poll_review_pending`), and have the trace name each call the same way,
   from the input the code was given, never from what it decided. Then `coverage.actions`
   says which in-between states the tests reached.
4. **Add progress, and a mutation that refuses.** A rule that nothing bad happens passes for
   code that does nothing. Add a property that eligible work is taken, with fairness on the
   scheduler, and a mutation that refuses every eligible request, which must break it:

   ```rust
   fn work_is_taken() -> Temporal {
       leads_to(fn(s: State) { s.someone_ready() }, fn(s: State) { !s.someone_ready() })
   }
   ```

   Make "do nothing" an action (`idle`) that is enabled only when nothing may go. A finite
   trace then checks each tick: an idle tick beside eligible work doesn't match (exit `14`).
5. **Compare the model's steps with the generator's schedules.** List what the test
   generator always changes together, never does, or always does in one order. Each is a
   state or a step that no generated test reaches. Pool `coverage.actions` over the suite's
   `spock trace check --json` reports: in the example, 20 traces from a generator that
   published three fields at once all matched, on the old code too, and two poll situations
   were never covered. One trace with `--require-all-actions` exits `16`.
6. **Let the model pick the steps.** A `test` block with `mode = drive` sends the code one
   step of the model at a time ([`testing-real-code.md`](testing-real-code.md)), so it reaches
   the states between fields. Raise `seeds` until the coverage gate passes: in the example,
   20 runs of 30 steps covered 11 of 12 actions and 100 runs covered all 12, and the old code
   diverged, shrunk to 2 steps.
7. **Keep one run that no generator wrote.** Write down an order the real system was seen
   to take (from an incident or a production log), and check it as a trace. It doesn't share
   the generator's assumptions.
8. **Say what was verified where.** A model check covers every behavior of the model within
   its bounds. A trace or a driven run covers that run of the code. Fairness and atomicity are
   assumptions about the environment: for each one, say whether a model, a trace or nothing
   checked it.

## 5. Choose the Right Verification Mode

| Question | Mode | Why |
|---|---|---|
| Fast exploration / liveness / refinement on small sizes | `spock check` | Native machine-code search, checks liveness & temporal formulas |
| Extreme `Int` thresholds / machine arithmetic | `spock check --symbolic --depth N` | Unbounded Z3/cvc5 integer solving; model checked bounds, wraparound, or saturation explicitly |
| Proof across ALL sizes (`type RM;`, `const N: Int;`) | `spock prove` | Inductive proof via EPR + Z3/cvc5; decodes concrete CTIs |
| Rust implementation matches the spec | `spock_trace` / `spock trace` | Checks `tracing` / `log` / NDJSON runs line by line with coverage gates |
| Real code, driven by the model or run under injected faults | `spock test` with `test` blocks (0.18) | `mode = drive` steers a driver toward unexplored states and shrinks a failure; `mode = dst` runs a WASI build under seeds and faults ([`testing-real-code.md`](testing-real-code.md)) |

Remember: finite `spock check` treats `Int` as signed 64-bit integers and exits `150` on overflow; `--symbolic` and `spock prove` use **mathematical unbounded integers (`Int`)** and never overflow, wrap, or saturate automatically (`I64_MAX + 1` evaluates to `9_223_372_036_854_775_808`, not `-9_223_372_036_854_775_808`). Explicitly model the production code's exact integer semantics (checked bounds, modular wrapping helper, or saturating clamp helper — see [`proofs-and-symbolic.md`](proofs-and-symbolic.md)) before claiming overflow, wrapping, or saturation is verified.

## 6. Writing Strong Inductive Invariants (`spock prove`)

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

## 7. Keeping `spock prove` Fast & Decidable (Avoiding Exit `15` `unknown`)

- **Prefer quantifiers over unsupported set cardinalities.** On unbounded sets/maps in `spock prove`, `s.len() == 0`, `s.len() <= 1`, `s.len() == 1`, and `s.len() >= 2` are supported directly. For quorum or general reasoning, express uniqueness/intersection with `all` / `exists` quantifiers instead of arithmetic on `.len()`.
- **Split long conjunctions into small named helpers** (`inductive = [State::inv_phase, State::inv_msgs, State::inv_owner]`) so obligations run cleanly in parallel and a failed obligation points straight to the weak conjunct.
- **Minimize nonlinear arithmetic (`*`, `/`, `%` by non-constant variables)** in `inductive` formulas — linear arithmetic + arrays + equality (EPR/SMT) solves in milliseconds; modulo over an unbound `N` (`(p + N - 1) % N`) may need helper invariants or larger `--timeout`.
- **Inspect stubborn obligations** by splitting them (above), or try `--solver cvc5`. `spock x dump-smt FILE --symbolic --depth N` prints the SMT-LIB of a bounded run.
- **Remember unchecked rules**: `spock prove` skips `deadlock` and temporal `properties` (liveness, branching, past, probability), reporting them in `unchecked`; keep `deadlock = false;` in proof models and verify deadlock + liveness on finite instances with `spock check`.

## 8. Model Hygiene Checklist Before Trusting Results

- [ ] Every action sets every changed field explicitly (`Self { ..self, ... }`) and splits non-atomic steps.
- [ ] Every terminal model declares either `terminal = State::is_done;` (so unexpected deadlocks still fail) or `deadlock = false;`.
- [ ] Temporal properties never share a model with `symmetry` (check safety with symmetry, liveness without it). spock refuses liveness under symmetry and branching or past properties under a `view`.
- [ ] A `view` (0.18) keeps every field that the invariants, properties, guards and steps read. A view that drops one can hide a violation, and spock doesn't warn; compare with the model without the view on a small size.
- [ ] A field that only grows has a range, a `constraint` or a `view`. Otherwise the check runs until `--max-distinct`, `--max-memory`, or the floor of free memory that spock keeps, and stops with `Out of available memory` (exit `150`).
- [ ] `spock lint` reports no `dead-action` or `dead-arm` warning you can't explain.
- [ ] Every model with `expect = ok` has a companion bug variant (`expect = invariant(...)`) in the same `.spock` file run by `spock check`.
- [ ] No fact is a flag that the code under test computes, and each action that writes several facts at once names what makes them atomic.
- [ ] A generated test suite was compared with the model's steps: its pooled coverage, a driven run (`mode = drive`) or a replayed witness, and one run that no generator wrote.
- [ ] Any spec modeling production Rust code has at least one `spock_trace` or `spock trace` test with `--require-all-actions` / `--require-all-fields` (with ghost fields, `--require-fields` naming the real ones).

## 9. Reference Specs (`leostera/spock/specs` & `tlaplus/Examples`)

A curated, locally verified runnable subset (`22/22` passing models, including `tcommit_unbounded.spock` for `spock prove` and the `store` trait examples) is bundled right here in [`examples/README.md`](examples/README.md).

For the full upstream corpus (134 `.spock` files under `specs/` at `v0.18.0`, including `recovery_choices.spock` for branching, `shipping_history.spock` for past, `retrying_delivery.spock` for probability and `packet_sequence.spock` for fixed-width integers) alongside its TLA+ counterparts, compare [leostera/spock/specs](https://github.com/leostera/spock/tree/main/specs) with [tlaplus/Examples](https://github.com/tlaplus/Examples) as a side-by-side Rosetta Stone for translating TLA+ models into typed `.spock`:

| `.spock` spec (`leostera/spock/specs`) | Concepts demonstrated |
|---|---|
| `two_phase.spock`, `tcommit.spock` | `refines` refinement checking, message sets, and unbounded `spock prove` |
| `paxos.spock`, `multi_paxos.spock` | Typed structs/enums, quorums, and inductive invariants |
| `ewd840.spock`, `ewd998.spock` | Ring/termination detection and `symmetry` |
| `simple_allocator.spock`, `scheduling_allocator.spock`, `allocator_implementation.spock` | Layered refinement and fairness/liveness properties |
| `disruptor_mpmc.spock`, `bakery.spock`, `chang_roberts.spock`, `lamport_mutex.spock` | Lock-free ring buffers and mutual-exclusion protocols |
| `ddmin.spock`, `dst/spock_check_dst.spock`, `dst/spock_cache_dst.spock` (0.18) | A proof of the shrinker that `spock test` uses, and models with `test` blocks that run spock's own code under `mode = dst` |
| `examples/escrow_ghost.spock`, `order_pipeline.spock`, `wait_for_deadlock.spock`, `token_bucket_rational.spock`, `generic_pipeline.spock` (0.17) | Ghost fields, `Result` and `?`, `.closure()` and `.reachable()`, `Rational` with `spock prove`, generic `fn`s and combinators |
