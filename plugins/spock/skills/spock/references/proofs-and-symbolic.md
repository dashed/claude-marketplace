# Bounded Symbolic Checking & Unbounded Inductive Proofs

Covers `spock check --symbolic`, `spock prove`, `spock test` auto-dispatch, CTI triage, and current `spock 0.11.0` SMT boundaries (RFD0009, `crates/spock/{src/prove.rs,src/test_cmd.rs,tests/prove.rs}`).

## Explicit vs Symbolic BMC vs Inductive Proof

| Engine Mode | Quantifies Over | Integer Semantics | Checks Deadlock & Liveness? | Best Use |
|---|---|---|---|---|
| `spock check` (explicit) | Finite atoms/consts declared in `model` | 64-bit signed (`exit 150` runtime error on overflow) | Yes | Finite protocol search, fairness/liveness (`~>`, `eventually`), refinement |
| `spock check --symbolic --depth N` | Allows unbound `type T;` and `const N: Ty;` (bounded depth `N`) | Mathematical unbounded integers (no auto wrap/saturate/trap) | No (listed in `unchecked`) | Finding bugs at large thresholds or with explicitly modeled wrap/saturation/overflow bounds |
| `spock prove` | Allows unbound `type T;` and `const N: Ty;` (ALL reachable depths) | Mathematical unbounded integers (no auto wrap/saturate/trap) | No (listed in `unchecked`) | Proving safety (`invariants`, `inductive`, `step_properties`) for all sizes & steps |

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

## Modeling Machine-Integer Semantics Under SMT

Both `spock check --symbolic` and `spock prove` encode `Int` as **mathematical unbounded integers**, whereas `spock check` (explicit mode) evaluates `Int` as signed 64-bit machine integers (`exit 150` on overflow) and real CPUs/languages may trap, wrap, or saturate:

| Expression (at `I64_MAX`) | Mathematical `Int` (`--symbolic` / `prove`) | Wrapping signed 64-bit | Saturating signed 64-bit | Explicit `spock check` |
|---|---|---|---|---|
| `9_223_372_036_854_775_807 + 1` | `9_223_372_036_854_775_808` | `-9_223_372_036_854_775_808` | `9_223_372_036_854_775_807` | Runtime overflow error (`exit 150`) |

Never claim machine overflow, wraparound, or saturation is verified from bare `+`, `-`, or `*` under `--symbolic` or `spock prove`. Explicitly encode the implementation's integer semantics in `.spock` helpers:

```rust
const I64_MAX: Int = 9_223_372_036_854_775_807;
const U32_MOD: Int = 4_294_967_296; // keep integer literals within signed i64

// 1. Checked / non-overflowing addition (verify via range type or invariant <= MAX)
fn checked_add_ok(a: Int, b: Int, max: Int) -> Bool {
    a >= 0 && b >= 0 && a + b <= max
}

// 2. Wrapping unsigned N-bit addition (linear arithmetic stays fast in Z3/cvc5)
fn wrapping_add_u32(a: Int, b: Int) -> Int {
    if a + b >= U32_MOD { a + b - U32_MOD } else { a + b }
}

// 3. Saturating addition / subtraction (e.g., Duration::saturating_add)
fn saturating_add(a: Int, b: Int, max: Int) -> Int {
    if a + b > max { max } else { a + b }
}

fn saturating_sub(a: Int, b: Int) -> Int {
    if a < b { 0 } else { a - b }
}
```

Prefer linear conditional wrapping (`if a + b >= MOD { a + b - MOD } ...`) over nonlinear `%` in `inductive` invariants, and keep literal bounds + decoded SMT witnesses within signed `i64` (up to `I64_MAX`; note bare `+ 1` past `I64_MAX` works symbolically when not decoded directly as a field value).

## Counterexample to Induction (CTI) & Reachability Triage

When consecution or safety fails (exit `12`), `spock prove` decodes a concrete `pre-state`, `step` action/args, and `post-state`, then automatically runs bounded symbolic reachability from `Init` up to `--triage-depth N` (default `6`; `--triage-depth 0` disables). Distinguish all four outcomes carefully before deciding whether to change code or strengthen your proof:

| Outcome | What failed & triage result | Correct interpretation & next action |
|---|---|---|
| **1. Safety violation is reachable** | `safety_invariant`, `init_property`, `step_property`, `init_type`, or `step_type` fails with a reachable witness (or a reachable `step_inductive` step also breaks `invariants`) | **Actual modeled safety bug.** Replay against the real implementation, then fix the protocol, code, or spec. |
| **2. Inductive helper violation is reachable** | `init_inductive` or `step_inductive` fails on a predicate in `inductive` with a reachable witness from `Init`, while all `invariants` still hold | **The proposed `inductive` helper is false (too strong).** Fix or weaken the helper invariant; do **not** modify production code for a broken proof helper. |
| **3. Counterexample not reached within `N` steps** | Triage prints `unreachable within N steps` (`--triage-depth N`) | **Bounded reachability check failed — reachability beyond `N` steps remains unresolved** (this is **not** proof of unreachability). Inspect `pre-state` semantically, raise `--triage-depth`, check a small instance with `spock check`, or run `--symbolic --depth > N`. |
| **4. Counterexample proven/confirmed unreachable** | Protocol invariants, case analysis, or induction establish that `pre-state` cannot occur on any reachable execution | **Genuine unreachable CTI.** Strengthen `inductive` with the missing structural invariant excluding `pre-state`. |

Tip: if you tentatively add a clause to `inductive` to block an unresolved (`> N`-step) `pre-state` and that clause is actually false on deep reachable states, `spock prove` will push the counterexample backwards toward `Init` on subsequent runs until the reachable violation surfaces within `--triage-depth`.

## Solver Tips & v0.11.0 Feature Boundaries

- **Cardinals on unbounded sets/maps**: `s.len() == 0`, `s.len() <= 1`, `s.len() == 1`, and `s.len() >= 2` are translated directly without finite unrolling. Avoid general arithmetic over arbitrary-size `.len()` when `all` / `any` quantifiers suffice.
- **Handling `unknown` / timeout (exit `15`)**: Split large `inductive` predicates into separate functions, raise `--timeout 30`, test `--solver cvc5`, and inspect generated SMT-LIB2 with `--dump-smt`.
- **Caching**: Both `spock prove` and `spock test` cache proof results (`--no-cache`, `--cache-dir`).
- **`spock 0.11.0` implementation boundary**: `spock prove` and `spock check --symbolic` are fully shipped. RFD0009 proposals for inline `where` type refinements, `requires`/`ensures` function contracts, and `spock export --lean` are still draft RFD items and are not yet parsed in `spock 0.11.0`.
