# Refinement, Multi-File Specs, Liveness, & Symmetry

Covers `use`, `spec`, `refines`, temporal/fairness formulas, and `symmetry` (`crates/spock_syntax`, `RFD0005`, `RFD0006`, `RFD0007`).

## Multi-File Specs (`use`) & `spec` Blocks

Share types/definitions or refine another `.spock` module in the same directory:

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

## Typed Refinement (`refines`)

`refines = [abs::main via State::as_abs]` compiles down to three checks:
1. **Initial states**: for every initial concrete state `i`, `as_abs(i)` is a valid initial state of `abs::main`.
2. **Steps / Stuttering**: for every step `x -> y`, either `as_abs(y) == as_abs(x)` (concrete internal stutter) OR `as_abs(x) -> as_abs(y)` is a valid `abs::main.next` transition. Broken steps report as `step property refines ... is violated`.
3. **Fairness**: every fairness obligation of `abs::main` holds on the mapped behavior (`weakly_fair` / `strongly_fair` interpreted through `as_abs`).

High-value engineering use case: keep two concrete implementations (e.g., primary ingest vs secondary/seedbox pipeline) both refining one shared canonical `spec`, catching semantic drift automatically under `spock test`.

## Liveness & Fairness (`Temporal`, `weakly_fair`, `strongly_fair`)

```rust
impl State {
    fn termination() -> Temporal {
        all p: Proc { eventually(|s: State| s.pc[p] == Done) }
    }
    fn progress() -> Temporal {
        all p: Proc { leads_to(|s: State| s.pc[p] == Wait, |s: State| s.pc[p] == Critical) }
    }
    fn always_moves() -> Temporal {
        always(eventually(|s: State, next: State| s.step(next) && next.hr != s.hr))
    }
    fn liveness() -> Fairness {
        all p: Proc { weakly_fair(|s: State| s.work(p)) }
    }
}
```

- **Operators**: `always(p)`, `eventually(p)`, `leads_to(p, q)` (stuttering-insensitive `always(p ==> eventually(q))`), plus `!`, `&&`, `||`, `==>`, and universal/existential quantifiers over constant finite domains.
- **Step closures `|s: State, next: State| ...`**: under `always` they match stuttering (`[P]_state`), under `eventually` they require a non-stuttering change (`<<P>>_state`). Placing a step closure outside `always`/`eventually` is rejected by level checking.
- **Weak vs Strong fairness**:
  - `weakly_fair(|s: State| s.a())`: continuously enabled (meaning a step that changes `state` or a `changes:` view) implies eventually taken.
  - `strongly_fair(|s: State| s.a())`: infinitely often enabled implies infinitely often taken.
  - Narrow what counts as a state change with `changes: |s: State| (s.x, s.y)` on fairness closures if history/counter variables change idly.
- **Liveness as a property**: return `Fairness` and list `State::liveness` in `properties = [...]` to check `Fairness` as a claim (not assumption).
- **Reading lasso counterexamples**:
  - `then stutters forever` → fairness missing or `terminal` halt reached (`back_to` points to last index in `--json`).
  - `then back to state N forever` → cycle back to 1-based state `N` (`back_to` + `back_step` in `--json`).

## Symmetry & Views

- **`symmetry = [Acceptor, Value];`**: canonicalizes states across all permutations of the named atom types (exponential reduction up to `n1! * n2!`).
- **Safety checks only**: liveness/temporal `properties` **cannot** be combined with `symmetry` (nor with `view`). Split safety (symmetric) and liveness (smaller concrete atoms without `symmetry`) into two models in the same file.
- **Soundness traps**:
  - `spock` refuses constants that name individual symmetric atoms (e.g., `const LEADER: Acceptor = a1;`).
  - `choose x in s { p }` picks the least element in canonical order and breaks symmetry — never rely on `choose` over a symmetric type if the choice matters.
  - Permutation groups larger than `9! = 362,880` are rejected to avoid excessive per-state canonicalization cost.
- **`view = State::view;`**: RFD0007 specifies state projection views (`view = ...`), though the upstream skill notes runtime `view` evaluation is not yet enabled in `spock 0.11.0`, which rejects a model with `view` (exit `150`: "the engine doesn't check views yet") (prefer explicit state fields or `statechart --view` when projection views are required).
