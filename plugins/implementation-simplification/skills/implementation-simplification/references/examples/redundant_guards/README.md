# Worked Example: Subtractive Verification of Redundant Guards & Shadow State

End-to-end demonstration of `implementation-simplification` using **`statechart`** to surface non-load-bearing defensive checks and **`spock`** to prove the **3-Part Redundancy Proof** before deleting them.

## Stage 1 — Discover Candidates with `statechart` (`BeforeDispatch.tla`)

[`BeforeDispatch.tla`](BeforeDispatch.tla) models a bounded job dispatcher (`queued`, `running`, `done`) with a derived shadow set `active_jobs` and three guards tagged as positive-position `Assume_*` operators:
- `G1`: `Assume_GuardNotDone(j)` (`j \notin done` at `Complete`)
- `G2`: `Assume_GuardActiveShadow(j)` (`j \in active_jobs` at `Complete`)
- `G3`: `Assume_GuardWorkerIdle(w)` (`\A j2 \in Jobs : <<w, j2>> \notin running` at `Assign`)

```sh
rm -rf /tmp/is-before-dispatch
uv run --no-config --quiet --script ../../../../../statechart/skills/statechart/scripts/statechart.py \
  BeforeDispatch.tla --view view.py --out /tmp/is-before-dispatch
```

Observed verdict (`exit 0`): **`TLC reached 14 states and 25 steps. The chart draws 6 states and 6 arrows.`** (`The chart does not draw 1 steps that stay in one chart state.`), holding all 5 rules (`PhasesDisjoint`, `ShadowMatchesRunning`, `OneJobPerWorker`, `OneWorkerPerJob`, `NoDeadlock`) with `## Assumptions`:

- `Every holding rule still holds without Assume_GuardNotDone.` → **`G1` candidate for deletion**
- `Every holding rule still holds without Assume_GuardActiveShadow.` → **`G2` (+ `active_jobs`) candidate for deletion**
- `OneJobPerWorker holds only under Assume_GuardWorkerIdle.` → **`G3` is load-bearing; must stay**

## Stages 2 & 3 — Intended Contract (`dispatch_contract.spock`) & 3-Part Redundancy Proof (`dispatch_simplify.spock`)

We define the minimal intended contract in [`dispatch_contract.spock`](dispatch_contract.spock) (`queued`, `running`, `done`, omitting `active_jobs`), then verify deletions in [`dispatch_simplify.spock`](dispatch_simplify.spock):

```sh
spock check --no-cache .
spock prove --no-cache dispatch_contract.spock --model unbounded
spock prove --no-cache dispatch_simplify.spock --model implication_unbounded_proof
spock prove --no-cache dispatch_simplify.spock --model simplified_unbounded_proof
```

Observed results (`spock check --no-cache .` with spock 0.17.0 and 0.18.0: **`7 models: 7 passed, 0 failed (0.02 s)`**, the same counts as on 0.13):

- [`dispatch_contract.spock`](dispatch_contract.spock) `unbounded`: **`proved 15/15 obligations (0.01 s)`** (`spock prove`: `0.00 s`) across arbitrary `Worker` and `Job` domains.
- `witness_complete_reachable`: **`ok (invariant(State::never_completed), 0.03 s)`** — proves `complete` fires cleanly (non-vacuity witness).
- `implication_unbounded_proof`: **`proved 33/33 obligations (0.01 s)`** (`spock prove`: `0.01 s`) — proves `g1_implied_at_complete` and `g2_implied_at_complete` hold inductively for all worker/job cardinalities.
- `simplified_refines_contract`: **`ok (6 distinct, 0.04 s)`** — with `KEEP_SHADOW = false`, `KEEP_G1 = false`, `KEEP_G2 = false`, and `KEEP_G3 = true`, the simplified dispatcher refines `dispatch_contract::main` via `State::as_contract` (`symmetry = [Worker, Job]`, `deadlock = true`).
- `simplified_liveness`: **`ok (14 distinct, 0.04 s)`** — verifies temporal termination `queued_jobs_finish` (`leads_to(j in queued, j in done)`) under weak fairness without `symmetry`.
- `simplified_unbounded_proof`: **`proved 35/35 obligations (0.01 s)`** (`spock prove`: `0.00 s`) — proves `phases_disjoint`, `one_job_per_worker`, and `one_worker_per_job` indefinitely without `active_jobs`, `G1`, or `G2`.
- `negative_control_unsafe_delete_g3`: **`ok (invariant(State::one_job_per_worker), 0.03 s)`** — deleting load-bearing `G3` (`KEEP_G3 = false`) immediately violates `one_job_per_worker`.

## Stage 4 — Ledgers

### Deletion Ledger

| Target Area | Removed Mechanism | Remaining Enforcer | Proof Level & Evidence | Negative Control |
|---|---|---|---|---|
| `Complete(w, j)` | `G1: !(j in done)` | `(w, j) in running` + `phases_disjoint` | Level 3: `witness_complete_reachable` + `implication_unbounded_proof` (`33/33`) + single-owner private module boundary | `negative_control_unsafe_delete_g3` catches dropping `G3` |
| `Complete(w, j)` & dispatcher state | `G2: j in active_jobs` & derived `active_jobs` shadow set | `(w, j) in running` (source of truth) | Level 3: `BeforeDispatch.tla` (`ShadowMatchesRunning`), `implication_unbounded_proof` (`33/33`), `simplified_refines_contract`, `simplified_unbounded_proof` (`35/35`) | `negative_control_unsafe_delete_g3` |

### 3-Tier Guarantee Ledger

| Guarantee | Enforcement Tier | Evidence / Artifact | Assumption / Scope |
|---|---|---|---|
| `queued`/`running`/`done` exclusivity & single module writer | **Structurally enforced** | Private state fields with no external `active_jobs` setter or redundant `complete` validation | Assumes callers use the dispatcher methods rather than `unsafe`/FFI reflection |
| Dispatch lifecycle conformance & guard failure regression | **Runtime-checked / traced** | Unit tests + `spock_trace` / `everystate conform -trace` exercising `Assign`, `Complete`, and idle worker rejection | Finite workload permutations executed in tests |
| Guard implication, refinement, termination, and unbounded safety | **Model-only / assumed** | `BeforeDispatch.tla` (`14` states, `Assume_*`), `implication_unbounded_proof` (`33/33`), `simplified_unbounded_proof` (`35/35`), `simplified_refines_contract`, `simplified_liveness` | Assumes real dispatcher actions match modeled preconditions and `G3` (`KEEP_G3 = true`) stays intact |
