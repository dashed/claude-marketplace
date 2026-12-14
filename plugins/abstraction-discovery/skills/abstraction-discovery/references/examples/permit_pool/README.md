# Worked Example: Scoped Resource Permit Pool

End-to-end demonstration of `abstraction-discovery` turning distributed resource-counter bugs into a locally verified, refined ownership abstraction.

## Stage 1 — Before (`BeforePool.tla`)

[`BeforePool.tla`](BeforePool.tla) models distributed resource accounting (`worker[w]` and a shared `in_use` counter updated across callers, with `Cap = 1`):

```sh
rm -rf /tmp/ad-before-pool
uv run --no-config --quiet --script ../../../../../statechart/skills/statechart/scripts/statechart.py \
  BeforePool.tla --view view.py --out /tmp/ad-before-pool
```

Observed verdict (`exit 1`): **`TLC reached 28 states and 63 steps. The chart draws 18 states and 33 arrows.`** Three safety invariants fail with concrete shortest paths:

- **`NoUnderflow`** (`1` step): `0 working and 0 cancelled with counter at 0` → unowned cleanup decrements counter → `counter at -1`.
- **`CounterMatchesActive`** (`1` step): same spurious decrement breaks `in_use = active` synchronization (`0` active vs counter `-1`).
- **`WithinCapacity`** (`3` steps): `w1` acquires (`1` active, counter `1`) → unowned cleanup decrements counter (`1` active, counter `0`) → `w2` acquires (`2` working workers, exceeding `Cap = 1`).

## Stage 2 & 3 — Intended Contract (`abstract_pool.spock`) & Candidate (`scoped_permit_pool.spock`)

Instead of piling extra `if in_use > 0` guards onto callers, we specify the **intended caller contract** in [`abstract_pool.spock`](abstract_pool.spock) (`held: Set<(Worker, Permit)>` enforcing exclusive permit ownership and at-most-one permit per worker) and verify a single-owner pool candidate in [`scoped_permit_pool.spock`](scoped_permit_pool.spock) with explicit cancellation drain (`pool_free`, `active`, `draining`):

```sh
spock check --no-cache .
spock prove --no-cache abstract_pool.spock --model unbounded
spock prove --no-cache scoped_permit_pool.spock --model unbounded_proof
```

Observed results (`spock check --no-cache .` with spock 0.17.0 and 0.18.0: **`5 models: 5 passed, 0 failed (0.02 s)`**, the same counts as on 0.13):

- [`abstract_pool.spock`](abstract_pool.spock) `unbounded`: **`proved 8/8 obligations (0.01 s)`** for arbitrary `Worker` and `Permit` sets (`spock prove`: `0.00 s`).
- `finite_refines`: **`ok (6 distinct, 0.04 s)`** — checks `exclusive_ownership`, `no_premature_reuse`, and symmetric refinement `refines = [abstract_pool::main via State::as_abstract]` (canceling moves `(w, p)` from `active` to `draining` without changing `active | draining`, stuttering cleanly on the abstract contract).
- `finite_liveness`: **`ok (5 distinct, 0.03 s)`** — verifies temporal `drains_complete` (`leads_to((w, p) in draining, !((w, p) in draining))`) under weak fairness on `finish_drain`.
- `unbounded_proof`: **`ok (proved 32/32 obligations, 0.03 s)`** — inductive proof (`exclusive_ownership`, `no_premature_reuse`, `one_per_worker`, `phases_disjoint`) across unbounded `Worker` and `Permit` domains (relational `Set<(Worker, Permit)>` stays inside `spock`'s pure-Rust EPR fragment).
- `mutation_naive_drop`: **`ok (invariant(State::no_premature_reuse), 0.03 s)`** — mandatory mutation check toggling `NAIVE_DROP = true` (simulating synchronous Rust `Drop` marking `p` free before async teardown completes), confirming `no_premature_reuse` fails immediately on `cancel`.

## Stage 4 — Displacement & 3-Tier Guarantee Ledgers

### Displacement Ledger

| Removed / Consolidated Mechanism | What Replaces It |
|---|---|
| Shared mutable `in_use` counter & `if in_use < Cap` caller check | Private `pool_free` / `active` / `draining` pool ownership (`acquire()` returns non-`Clone` linear handle) |
| Call-site `ReleaseNormal` / defensive `DoubleReleaseOnCleanup` paths | Explicit handle consumption or scoped `.execute()` + pool-controlled explicit async drain (`finish_drain`) |
| Ad-hoc cancellation flag checks | `draining` pool state preventing premature permit reuse until async teardown completes |

### 3-Tier Guarantee Ledger

| Guarantee | Enforcement Tier | Evidence / Artifact |
|---|---|---|
| At most one owner per permit at runtime; no caller can forge, clone, or double-release a handle | **Structurally enforced** | Private constructor fields, non-`Clone` linear `Permit` handle consumed on `release`/`drain`, plus `compile_fail` doctests |
| Pool capacity, drain-before-reuse ordering (`cancel` -> `finish_drain` -> `pool_free`), and refusal of negative release counts | **Runtime-checked / traced** | `spock_trace` Trace assertions with `--require-all-actions --require-all-fields` + async cancellation integration test |
| Exclusive ownership (`exclusive_ownership`) and non-premature reuse (`no_premature_reuse`) across all worker/permit cardinalities | **Model-only / assumed** | `scoped_permit_pool.spock` `unbounded_proof` (`32/32` obligations) & `finite_refines`, assuming cancellation transitions enter `finish_drain` rather than bypassing the pool |
