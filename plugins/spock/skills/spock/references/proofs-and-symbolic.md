# Bounded Symbolic Checking & Unbounded Inductive Proofs

Covers `spock check --symbolic`, `spock prove`, the dispatch of unbound models to `spock prove`, CTI triage, `expect` grading of proofs, and the SMT boundaries of spock 0.18.0 (checked with a build of the `v0.18.0` tag; RFD0009, RFD0021). Both need `z3` (or `cvc5` with `--solver cvc5`) on `PATH`; `brew install z3` or `apt install z3`. The flags are in [cli-and-json.md](cli-and-json.md): `prove` takes `--solver`, `--timeout` (default `10` seconds per obligation), `--no-vacuity` and `--triage-depth` (default `6`); `--symbolic` takes `--depth` (default `10`), `--solver` and `--timeout` (default `30` seconds per query), and conflicts with `--exact` and `--gpu`.

## Explicit vs Symbolic BMC vs Inductive Proof

| Engine Mode | Quantifies Over | Integer Semantics | Checks Deadlock & Liveness? | Best Use |
|---|---|---|---|---|
| `spock check` (explicit) | Finite atoms/consts declared in `model` | 64-bit signed (`exit 150` runtime error on overflow); fixed-width types exactly | Yes | Finite protocol search, fairness/liveness (`~>`, `eventually`), branching, past and probability properties, refinement |
| `spock check --symbolic --depth N` | Allows unbound `type T;` and `const N: Ty;` (bounded depth `N`) | Mathematical unbounded integers (no auto wrap/saturate/trap) | No (listed in `unchecked`) | Finding bugs at large thresholds or with explicitly modeled wrap/saturation/overflow bounds |
| `spock prove` | Allows unbound `type T;` and `const N: Ty;` (ALL reachable depths) | Mathematical unbounded integers (no auto wrap/saturate/trap) | No (listed in `unchecked`) | Proving safety (`invariants`, `inductive`, `step_properties`) for all sizes & steps |

Note: `spock check` (without `--symbolic`, and bare `spock`) **automatically sends** any model with unbound `type`s or unassigned `const`s to `spock prove`, and `expect = ok;` then needs `deadlock = false;` and no liveness property, which `prove` would leave in `unchecked`.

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
1. `vacuity`: `assumptions` are jointly satisfiable (skipped with `--no-vacuity`; contradictory assumptions fail the `vacuity` obligation, `error: assumptions are contradictory (vacuous proof)`, graded `got assumption`, and exit **`10`** under the hidden `--ignore-expect`).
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

When consecution or safety fails (graded exit `1` against `expect = ok`, raw exit `12`), `spock prove` decodes a concrete `pre-state`, `step` action/args, and `post-state`, then automatically runs bounded symbolic reachability from `Init` up to `--triage-depth N` (default `6`; `--triage-depth 0` disables). Distinguish all four outcomes carefully before deciding whether to change code or strengthen your proof:

| Outcome | What failed & triage result | Correct interpretation & next action |
|---|---|---|
| **1. Safety violation is reachable** | `safety_invariant`, `init_property`, `step_property`, `init_type`, or `step_type` fails with a reachable witness (or a reachable `step_inductive` step also breaks `invariants`) | **Actual modeled safety bug.** Replay against the real implementation, then fix the protocol, code, or spec. |
| **2. Inductive helper violation is reachable** | `init_inductive` or `step_inductive` fails on a predicate in `inductive` with a reachable witness from `Init`, while all `invariants` still hold | **The proposed `inductive` helper is false (too strong).** Fix or weaken the helper invariant; do **not** modify production code for a broken proof helper. |
| **3. Counterexample not reached within `N` steps** | Triage prints `unreachable within N steps` (`--triage-depth N`) | **Bounded reachability check failed — reachability beyond `N` steps remains unresolved** (this is **not** proof of unreachability). Inspect `pre-state` semantically, raise `--triage-depth`, check a small instance with `spock check`, or run `--symbolic --depth > N`. |
| **4. Counterexample proven/confirmed unreachable** | Protocol invariants, case analysis, or induction establish that `pre-state` cannot occur on any reachable execution | **Genuine unreachable CTI.** Strengthen `inductive` with the missing structural invariant excluding `pre-state`. |

Tip: if you tentatively add a clause to `inductive` to block an unresolved (`> N`-step) `pre-state` and that clause is actually false on deep reachable states, `spock prove` will push the counterexample backwards toward `Init` on subsequent runs until the reachable violation surfaces within `--triage-depth`.

## Grading a Proof Model's `expect`

`spock prove` and `spock check` grade a proof model like any other: exit `0`
when it proves what `expect = ok` says. An `unknown`, a rule left in `unchecked`, or a model
with nothing to prove is incomplete (exit `15`), never a pass. For a bug, though, only a
failure of `init` (`init_inductive`, `init_property`, `init_type`) is graded as the expected
violation. A counterexample to induction is not, even when triage reaches it:

```text
FAIL  pr.spock helper_expects: expected invariant(State::x_small), got counterexample to induction for State::x_small; not graded as an expected reachable violation
```

So keep each bug model a finite `spock check` model with `expect = invariant(..)`, and give
proof models `expect = ok`. Pass the hidden `--ignore-expect` to see a proof's raw exit code.

## Solver Tips & Feature Boundaries

- **Cardinals on unbounded sets/maps**: `s.len() == 0`, `s.len() <= 1`, `s.len() == 1`, and `s.len() >= 2` are translated directly without finite unrolling. Avoid general arithmetic over arbitrary-size `.len()` when `all` / `exists` quantifiers suffice.
- **Handling `unknown` / timeout (exit `15`)**: Split large `inductive` predicates into separate functions, raise `--timeout 30`, test `--solver cvc5`, and inspect the generated SMT-LIB2 with `spock x dump-smt` (or the hidden `--dump-smt`). For a proof it prints only the failed or `unknown` obligations, so nothing for a model that proves (`tcommit_unbounded.spock`); with `--symbolic` it prints every query.
- **Caching**: `spock prove` and `spock check` cache proof results (`--no-cache`, `--cache-dir`).
- **`Rational`** (0.17): linear rational arithmetic goes to the solver's reals (`LIRA`), so an
  inductive invariant over `+`, `-`, comparisons and multiplication by a constant proves
  (`proved 2/2 obligations`). A product of two `Rational`s is refused before solving
  (``nonlinear Rational multiplication is not supported in SMT (to preserve soundness between
  Q and R)``), so the model's grade fails: model it with a constant factor or check it
  explicitly. Ghost `#field`s are proof state the solver sees like any field.
- **Traits and generics**: a model over `any Trait` is made concrete first, so `prove` and `--symbolic` see the same flat state as a spec written without the trait; `--symbolic` checks each implementation's model.
- **`Nat` and fixed-width integers**: SMT reads `Nat` as an unbounded natural number. Fixed-width integers (`u8` … `i64`) stop `prove` and `--symbolic` with `error: SMT does not support fixed-width integers`; check them with explicit `spock check`, or model them with `Int` helpers as above.
- **Not proved**: `prove` and `--symbolic` list deadlock and temporal properties (liveness, branching, past and probability) in `unchecked`, and refuse a model with `random`. Check those on finite models with `spock check`.
- **Progress**: `prove` prints its phases and obligation counts on stderr, not states; `--quiet` and `--json` turn it off.
- **No memory limit**: `prove` and `--symbolic` don't take `--max-memory` and the host memory reserve doesn't stop them; the solver runs on its own. Bound a solver with `--timeout`.
- **Fixed in 0.18**: an audit fixed wrong verdicts in the EPR prover (quantifiers over a finite and an abstract type together), the SMT order of `choose` over maps, and CTI triage over abstract types, which now tries more than one size and no longer reports `unreachable` from one fixed size. Prove again a model proved with 0.16 or 0.17 that uses these.
- **Implementation boundary**: RFD0009 proposals for inline `where` type refinements, `requires`/`ensures` function contracts, and `spock export --lean` are still draft RFD items and are not parsed.
