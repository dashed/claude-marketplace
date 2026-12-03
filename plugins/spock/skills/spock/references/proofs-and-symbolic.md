# Bounded Symbolic Checking & Unbounded Inductive Proofs

Covers `spock check --symbolic`, `spock prove`, `spock test` auto-dispatch, CTI triage, and current `spock 0.10.0` SMT boundaries (RFD0009, `crates/spock/{src/prove.rs,src/test_cmd.rs,tests/prove.rs}`).

## Explicit vs Symbolic BMC vs Inductive Proof

| Engine Mode | Quantifies Over | Integer Semantics | Checks Deadlock & Liveness? | Best Use |
|---|---|---|---|---|
| `spock check` (explicit) | Finite atoms/consts declared in `model` | 64-bit signed (overflow is runtime error) | Yes | Finite protocol search, fairness/liveness (`~>`, `eventually`), refinement |
| `spock check --symbolic --depth N` | Allows unbound `type T;` and `const N: Ty;` (bounded depth `N`) | Mathematical unbounded integers | No (listed in `unchecked`) | Finding bugs at large/unbounded integers (e.g., TTL wraparound, arbitrary counters) |
| `spock prove` | Allows unbound `type T;` and `const N: Ty;` (ALL reachable depths) | Mathematical unbounded integers | No (listed in `unchecked`) | Proving safety (`invariants`, `inductive`, `step_properties`) for all sizes & steps |

Note: Explicit `spock check` rejects models with unbound `type` or `const` (exit `150`, directing you to `spock prove`). Conversely, `spock test` **automatically dispatches** any model containing unbound `abstract` types or unassigned `const`s to `spock prove` (and requires `deadlock = false;` + zero unchecked liveness properties for `expect = ok;`).

## Unbounded Proof Model Pattern

Leave atom types and size constants unbound so the proof holds universally:

```rust
type RM;
const N: Int;
type RmState = | Working | Prepared | Committed | Aborted

struct State { rm: Map<RM, RmState>, count: Int }

fn n_pos() -> Bool { N >= 1 }

impl State {
    action init() -> State {
        State { rm: { r -> Working for r: RM }, count: 0 }
    }
    // ... prepare, commit, abort, next ...

    fn consistent(self) -> Bool {
        all r1: RM, r2: RM { !(self.rm[r1] == Aborted && self.rm[r2] == Committed) }
    }

    fn ind_inv(self) -> Bool {
        self.consistent()
            && self.count >= 0
            && (all r: RM { self.rm[r] == Committed ==> all o: RM { self.rm[o] != Working } })
    }
}

model unbounded {
    init = State::init;
    next = State::next;
    assumptions = [n_pos];
    invariants = [State::consistent];
    inductive = [State::ind_inv];
    deadlock = false;
}
```

### The 9 Proof Obligation Kinds
`spock prove` decomposes checking into independent parallel SMT queries (logged under `kind` in `--json`):
1. `vacuity`: `assumptions` are jointly satisfiable (skipped with `--no-vacuity`; contradictory assumptions fail with **exit `10`**).
2. `init_type`: `init` satisfies declared field/constructor range bounds.
3. `init_inductive`: `init` satisfies `inductive`.
4. `init_property`: initial safety invariant checks (if needed).
5. `step_type`: arbitrary pre-state satisfying `type_ok && inductive` steps into declared ranges.
6. `step_inductive`: per `(action, conjunct)`, `type_ok && inductive` steps preserve each `inductive` conjunct.
7. `safety_invariant`: `type_ok && inductive ==> invariants`.
8. `step_property`: `type_ok && inductive` steps satisfy `step_properties`.
9. `well_defined`: division/lookup/bounds preconditions cannot fail on states satisfying `inductive`.

## Counterexample to Induction (CTI) & Reachability Triage

When consecution fails (exit `12`), `spock prove` decodes the SMT model into concrete `pre-state`, `step` action/args, and `post-state`, then automatically runs bounded symbolic reachability from `Init` up to `--triage-depth N` (default `6`; `--triage-depth 0` disables):

- **`triage: pre-state is reachable in K steps (real bug)`**: Prints a witness trace from `Init`. The protocol or invariant is genuinely broken.
- **`triage: pre-state is unreachable within 6 steps (strengthen inductive)`**: `pre-state` obeys your current `inductive` predicate in SMT, yet cannot actually be reached from `Init`. Inspect the concrete fields of `pre-state` and add the missing invariant conjunct to `inductive = [...]`.

## Solver Tips & v0.10.0 Feature Boundaries

- **Cardinals on unbounded sets/maps**: `s.len() == 0`, `s.len() <= 1`, `s.len() == 1`, and `s.len() >= 2` are translated directly without finite unrolling. Avoid general arithmetic over arbitrary-size `.len()` when `all` / `any` quantifiers suffice.
- **Handling `unknown` / timeout (exit `15`)**: Split large `inductive` predicates into separate functions, raise `--timeout 30`, test `--solver cvc5`, and inspect generated SMT-LIB2 with `--dump-smt`.
- **Caching**: Both `spock prove` and `spock test` cache proof results (`--no-cache`, `--cache-dir`).
- **`spock 0.10.0` implementation boundary**: `spock prove` and `spock check --symbolic` are fully shipped. RFD0009 proposals for inline `where` type refinements, `requires`/`ensures` function contracts, and `spock export --lean` are still draft RFD items and are not yet parsed in `spock 0.10.0`.
