# Refinement, Multi-File Specs, Temporal Properties, & Symmetry

Covers rooted `use`, `spec`, `refines`, temporal/fairness formulas, branching, past and probability properties, and `symmetry` (`crates/spock_syntax`, `RFD0005`, `RFD0006`, `RFD0007`, `RFD0012`, `RFD0020`), checked against spock 0.18.0 (the `v0.18.0` tag). For traits, generics and selective imports, see [`traits-and-composition.md`](traits-and-composition.md).

## Multi-File Specs (`use`) & `spec` Blocks

Share types/definitions or refine another `.spock` module. Every `use` is read from one
source root, not from the importing file's directory: the nearest directory named `spec`
above the file being checked, else that file's directory, or `--root DIR`. A module path is
`::`-separated names with an implicit `.spock`: `use lib::counter as counter;` reads
`lib/counter.spock` under the root. Absolute paths, `..`, links that escape the root, and
cycles are errors; two modules may share a dependency. Files in the same directory as the
entry (as below) still read each other with `use consensus`.

```rust
// consensus.spock
type Value;
struct State { chosen: Set<Value> }
// ...
spec main {
    init = State::init;
    next = State::next;
    fairness = [];
}
```

```rust
// voting.spock
use consensus { type Value = Value; } // must supply every unbound type/const declared in consensus.spock
// Optional alias & multiple instances (like TLA+ INSTANCE ... WITH):
// use paxos as small { const MAX_BALLOT = 1; }

impl State {
    fn as_consensus(self) -> consensus::State {
        consensus::State { chosen: self.chosen() }
    }
}

model three_acceptors {
    type Acceptor = {a1, a2, a3};
    type Value = {v1, v2};
    init = State::init;
    next = State::next;
    refines = [consensus::main via State::as_consensus];
    deadlock = false;
}
```

- Every unbound `type T;` and `const C: Ty;` in the used module must be provided inside `{ ... }`. Models inside the used module are ignored.
- Cross-module types remain distinct (`consensus::State != State`); share a type via alias (`type Buf = internal_memory::Buf;`) when both specs exchange identical values, and map variants explicitly via helper functions.
- Cyclic `use` imports are rejected; cache keys hash every transitively `use`d file.
- The 0.13.0 release reads `use other` from the importer's own directory and has no `--root`; 0.14 and 0.15 write `use lib/counter`, which 0.16 refuses (``a module path separates its names with `::`, not `/` ``).

## Typed Refinement (`refines`)

`refines = [abs::main via State::as_abs]` compiles down to three checks:
1. **Initial states**: for every initial concrete state `i`, `as_abs(i)` is a valid initial state of `abs::main`.
2. **Steps / Stuttering**: for every step `x -> y`, either `as_abs(y) == as_abs(x)` (concrete internal stutter) OR `as_abs(x) -> as_abs(y)` is a valid `abs::main.next` transition. Broken steps report as `step property refines ... is violated`.
3. **Fairness**: every fairness obligation of `abs::main` holds on the mapped behavior (`weakly_fair` / `strongly_fair` interpreted through `as_abs`).

High-value engineering use case: keep two concrete implementations (e.g., primary ingest vs secondary/seedbox pipeline) both refining one shared canonical `spec`, catching semantic drift automatically under `spock check`.

## Liveness & Fairness (`Temporal`, `weakly_fair`, `strongly_fair`)

```rust
impl State {
    fn termination() -> Temporal {
        all p: Proc { eventually(fn(s: State) { s.pc[p] == Done }) }
    }
    fn progress() -> Temporal {
        all p: Proc { leads_to(fn(s: State) { s.pc[p] == Wait }, fn(s: State) { s.pc[p] == Critical }) }
    }
    fn always_moves() -> Temporal {
        always(eventually(fn(s: State, next: State) { s.step(next) && next.hr != s.hr }))
    }
    fn liveness() -> Fairness {
        all p: Proc { weakly_fair(fn(s: State) { s.work(p) }) }
    }
}
```

- **Operators**: `always(p)`, `eventually(p)`, `leads_to(p, q)` (stuttering-insensitive `always(p ==> eventually(q))`), plus `!`, `&&`, `||`, `==>`, and `all` / `exists` quantifiers over constant finite domains (`any` only chooses steps).
- **Step closures `fn(s: State, next: State) { ... }`**: under `always` they match stuttering (`[P]_state`), under `eventually` they require a non-stuttering change (`<<P>>_state`). Placing a step closure outside `always`/`eventually` is rejected by level checking.
- **Weak vs Strong fairness**:
  - `weakly_fair(fn(s: State) { s.a() })`: continuously enabled (meaning a step that changes `state` or a `changes:` view) implies eventually taken.
  - `strongly_fair(fn(s: State) { s.a() })`: infinitely often enabled implies infinitely often taken.
  - Narrow what counts as a state change with `changes: fn(s: State) { (s.x, s.y) }` on fairness closures if history/counter variables change idly.
- **Liveness as a property**: return `Fairness` and list `State::liveness` in `properties = [...]` to check `Fairness` as a claim (not assumption).
- **Reading lasso counterexamples**:
  - `then stutters forever` → fairness missing or `terminal` halt reached (`back_to` points to last index in `--json`).
  - `then back to state N forever` → cycle back to 1-based state `N` (`back_to` + `back_step` in `--json`); the last line, `back to N: State::act(..)`, names the step that closes the cycle.
  - Since 0.18 the cycle takes no detours ([leostera/spock#59](https://github.com/leostera/spock/issues/59)): for the issue's lock with three processes and weak fairness, 0.17.0 printed 16 states, and 0.18.0 prints 4 (`request(a)`, `request(b)`, `acquire(b)`, then back to 2 by `release(b)`). Read a lasso from 0.17 or earlier as a violation, not as the shortest one.

## Branching, Past, & Probability Properties

These are checked after the search is complete, on the graph of every reachable state. A
model with one can't also have `symmetry`, a `view`, `constraints` or `step_constraints`, nor
model `fairness`, except for `possibly_fair` (below). `--gpu` checks it on the CPU, `spock prove` and `--symbolic` list it in
`unchecked` (and refuse a model with `random`), and `spock trace` refuses the model. When one breaks, the others not yet checked go into `unchecked`, so a bug
model that expects one of them should list only that one (or it fails its grade, exit `15`).

### Branching (what can happen next)

```rust
fn both_exits() -> Temporal {
    always(State::pending ==> (possibly(State::settled) && possibly(State::cancelled)))
}
fn must_settle() -> Temporal { inevitably(State::settled) }
fn settles_soon() -> Temporal { within(2) { inevitably(State::settled) } }
```

- `possibly(P)`: some path from here reaches `P`. `inevitably(P)`: every path that keeps
  changing the state reaches `P`. `possibly_next(P)`: one step that changes the state reaches
  `P`. They hold at every initial state; `always(possibly(P))` says recovery stays possible
  at every reachable state, not that every run recovers.
- `within(k) { .. }` bounds the `possibly`, `inevitably` and `always` inside it to `k`
  changes of state (a literal, not seconds); in `within(k) { leads_to(a, b) }` the bound is
  on the response. A deadlock outside `P` breaks `inevitably(P)` whatever the bound.
- The predicates are closed state predicates (`State::settled`, `fn(s: State) { .. }`); a
  quantifier around a branching operator isn't supported.
- A broken `possibly` reports a path to the state where it fails (JSON
  `"trace_kind": "branching_prefix"`): no single run shows that a goal can't be reached. A
  broken `inevitably` reports the path that avoids `P`, as a lasso or a deadlock.
- `possibly_fair(P)` asks for a path to `P` that a run fair to the model's `fairness` can go
  on from, and works in a model with `fairness`, where the other branching operators are
  refused. Without `fairness`, every path can go on fairly, so it is `possibly(P)`.
  `within(1) { possibly_fair(P) }` bounds the path to `P`, not what comes after.
- A passing top-level `possibly` or `possibly_fair` shows one shortest path to `P` in the
  JSON report's `witnesses` (`kind` `reachability` or `fair_reachability`), after checking
  every initial state. It is an example, not every path, and a fair witness is a prefix: it
  doesn't show the fair run after it. `scripts/trace_to_mermaid.py` draws it. Upstream
  `specs/fair_recovery.spock` shows both.

### Past (what happened before)

```rust
fn signed_before_shipping() -> Temporal { always(State::shipped ==> once(State::signed)) }
```

- The whole property is `always(H)`, where `H` uses `once(P)`, `historically(P)`,
  `since(P, Q)`, `previously(P)` (false at the start), `weak_previously(P)` (true at the
  start) and `prev_distinct(P)` (`P` at the last state before this run of equal states).
- `once(State::signed)` must hold on that shipment's own path; another path through
  `Signed` doesn't count.
- The check pairs each state with its history, so the pairs can outnumber the states; it
  stops at one million pairs unless `--max-distinct` says otherwise, and reaching the limit
  is an error. A past property can't be mixed with future ones in one formula.

### Probability (what happens almost surely)

```rust
action next(self) -> State {
    any {
        {
            require self.status == Waiting;
            random ack in {false, true} {
                if ack { State { status: Delivered } } else { self }
            }
        },
        { require CAN_PARK && self.status == Waiting; self },
    }
}
fn arrives() -> Temporal { almost_surely(eventually(State::delivered)) }
```

- `random x in SET { STATE }` gives each member of a finite set a positive chance; spock
  doesn't sample or weigh them. The scheduler picks an arm of `any`, not the draw's value.
- `almost_surely(eventually(P))`: every scheduler reaches `P` with probability 1.
  `positively_all(eventually(P))`: every scheduler reaches `P` with a positive chance.
  `positively_exists(eventually(P))`: some scheduler does.
- `next` is one arm or a top-level `any` of arms. Each arm is `let`s and `require`s, then one
  state or one `random` draw of a state; no action calls, nested `any`, or draws in `init`
  (`error: each arm of a random next must have only let or require prefixes, then one state
  or one direct random draw`). A model with `random` may have only probability properties
  (`error: a random model supports only whole qualitative probability properties`), so give
  it a `next` of its own.
- A broken probability property reports the initial state where it fails (JSON
  `"trace_kind": "probability_initial"`).

## Symmetry & Views

- **`symmetry = [Acceptor, Value];`**: canonicalizes states across all permutations of the named atom types (exponential reduction up to `n1! * n2!`).
- **Safety checks only**: liveness/temporal `properties` **cannot** be combined with `symmetry` (`error: the engine doesn't check liveness under symmetry yet: checking it on the classes of states can miss violations under fairness (RFD0007)`). Split safety (symmetric) and liveness (smaller concrete atoms without `symmetry`) into two models in the same file.
- **Soundness traps**:
  - `spock` refuses constants that name individual symmetric atoms (e.g., `const LEADER: Acceptor = a1;`).
  - `choose x in s { p }` picks the least element in canonical order and breaks symmetry — never rely on `choose` over a symmetric type if the choice matters.
  - Permutation groups larger than `9! = 362,880` are rejected to avoid excessive per-state canonicalization cost.
- **`view = State::v;`** (since 0.18): `v` is a `fn(self) -> T`. Two states with the same `v` count as one, and the first one found stands for both, as TLC's `VIEW` (RFD0007). A view can make a model finite: with `x` that cycles 0, 1, 2 and a `clock` that only grows, `view = State::v` with `fn v(self) -> Int { self.x }` gives 3 distinct states, where the model without it never ends. A trace still shows real states.
  - **A view can hide a violation, and spock doesn't warn.** The search explores only the first state of each class. With the same model and an invariant `self.clock < 5`, `spock check` says `ok`. Liveness is checked on the classes too: a model whose second initial state never reaches `c == 1` breaks `eventually(c == 1)` without the view and passes with a view that drops `c`. Keep in the view every field that the invariants, the properties, the guards and the steps read, and compare with a model without the view on a small size.
  - With `symmetry`, the view is taken of the least renaming of each state. A model with a view refuses branching properties (`the engine doesn't check branching properties with views`) and past ones (`cannot check pure-past safety: symmetry and views can merge unequal user states`), `--gpu` checks it on the CPU (`view functions are not yet supported on GPU`), and `spock prove` and `--symbolic` don't use it. A view that isn't `fn(self) -> T` is refused (`State::v must be fn(self) -> T to be the view`).
