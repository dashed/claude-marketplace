# Evaluation Scorecard, Deletion Ledger, & Hand-Off

Templates for comparing before vs after simplification (**Stages 2–3**) and delivering an honest **Stage 4** hand-off without overstating model proofs.

## 1. Before / After Simplification Scorecard

Compare baseline (`Before`) against the simplified implementation (`After`). Treat reductions as evidence alongside correctness and clarity — never sacrifice boundary safety merely to shrink SLOC:

| Criterion | Desired direction | Before | After | Evidence / Notes |
|---|---|---|---|---|
| **Production SLOC & decision branches** | Decrease | Lines / branches in scope | Remaining lines / branches | Distinguish production deletions from test changes |
| **Mutable & derived state variables** | Decrease | Primary + shadow/cache fields | Remaining source-of-truth fields | Name every deleted mirror/flag (`active_jobs`, etc.) |
| **Defensive guards & locks deleted** | Decrease | Guard count / lock sites | Remaining boundary checks | Map each removed check to its Proof Level (`0–3`) |
| **Wrapper / indirection depth** | Decrease | Hops / adapter layers removed | Direct call path | Note preserved module/ownership boundaries |
| **Duplicated policy/error paths** | Decrease | Number of divergent copies | Single canonical path | Confirm no caller behavior drift |
| **Caller obligations & API surface** | Maintain or decrease | Caller preconditions required | Equal or narrower contract | **Reject** if obligations merely moved onto callers |
| **Verified safety & liveness properties** | Maintain or increase | `statechart` / `spock` baseline | Witness + `refines` + `spock prove` + negative control | Cite exact model names, states, and obligation counts |
| **Unmodeled boundary assumptions** | Explicit & audited | Untracked assumptions | Audited external/FFI/recovery boundaries | Note any guard retained solely for untrusted input |

## 2. Deletion Ledger Template

Required in **Stage 2–3** before deleting production code (if "Removed Mechanism" is empty, reject as accretion; if "Boundary Audit" is blank on Level 2–3 code, do not delete):

| Target Area | Removed Mechanism (Guard / Field / Lock / Branch / Wrapper) | Remaining Enforcer | Proof Level & Evidence (Witness / Proof / Boundary Audit) | Negative Control Verified |
|---|---|---|---|---|
| *Example: Job complete path* | `G1: !(j in done)`, `G2: j in active_jobs`, `active_jobs` shadow set | Single transition chain (`queued` → `running` → `done`) | `witness_complete_reachable` (`done == {}` violated); `implication_unbounded_proof` (all obligations proved); private state, single writer, no FFI | `negative_control_unsafe_delete_g3` catches dropping `G3` (`one_job_per_worker`) |

## 3. Three-Tier Guarantee Ledger Template

Required in every **Stage 4** hand-off so formal model proofs are never presented as unconditional production proofs:

| Guarantee / Safety Property | Enforcement Tier | Verification / Enforcement Mechanism | Remaining Gap or Assumption |
|---|---|---|---|
| `<Boundary / invariant still enforced>` | **Structurally enforced** | Visibility/private module boundary, compiler exhaustiveness, deleted dead type state | e.g. unsafe FFI callers excluded |
| `<Contract conformance / behavior>` | **Runtime-checked / traced** | Unit & mutation tests, `spock_trace` (`--require-all-actions --require-all-fields`), `everystate conform -trace` | Finite trace inputs / fault scenarios executed |
| `<Unbounded guard redundancy / refinement>` | **Model-only / assumed** | `statechart` (`N` states, `Assume_*`), `spock prove` (`M/M` obligations), negative control verdict | Assumes production code has only the modeled transitions/writers and obeys integer bounds |

## 4. Stage 4 Hand-Off Checklist

Before concluding an implementation simplification task:

- [ ] Stage 1 inventory mapped writers, guard provenance, and (for Level 2–3 stateful/concurrent code) used `statechart` (`Assume_*` / `--witness`) rather than guessing redundancy.
- [ ] Early exits / escalations respected: trivial dead code stayed at Level 0–1; caller-enforced invariant problems escalated to `abstraction-discovery`.
- [ ] Every removed guard/field/lock passed **3-Part Redundancy Verification** (non-vacuous reachability witness, `spock` implication / `refines` / symbolic proof, and Boundary & Fault Provenance Audit) plus a **red negative control**.
- [ ] Rework in Stage 4 invalidated prior verification and user approval before re-entering deletion.
- [ ] `git diff` confirms actual deletion of every item in the Deletion Ledger (no deprecated shims kept alive) and net simplification without offloading checks onto callers.
- [ ] Production tests (plus `spock_trace` / `everystate conform` where applicable) pass cleanly, and the **3-Tier Guarantee Ledger** states assumptions honestly.

## 5. Reusable Agent Prompt Template

Paste into task prompts or project rules when requesting verified implementation simplification:

```markdown
Simplify this implementation using `implementation-simplification` (`statechart` + `spock`):
1. Inventory all mutable and derived state, writers, defensive guards, locks, branches,
   and wrappers. Take the Trivial Local Exit if compiler/linter/unit tests suffice;
   otherwise build a baseline `statechart` model with `Assume_*` probes on suspect
   guards to surface non-load-bearing machinery. Escalate to `abstraction-discovery`
   if removing checks requires a stronger caller boundary.
2. Specify the intended observable contract (`spec main` in `.spock`) and write a
   concrete Deletion Ledger naming every guard, shadow field, lock, branch, or wrapper
   to remove (zero complexity offloading to callers).
3. Complete the 3-Part Redundancy Proof before editing code: prove site reachability
   (`witness`), prove guard implication / contract refinement (`spock prove` or bounded
   symbolic with explicit integer bounds + finite liveness/deadlock without `symmetry`),
   audit unmodeled FFI/deserialization/crash boundaries, and include a failing negative
   control (`expect = invariant(...)`). Wait for approval in propose-first mode.
4. Delete displaced machinery incrementally, measure before/after complexity, bind code
   with tests / conformance traces (`spock_trace` or `everystate conform`), and deliver
   the Deletion Ledger + 3-Tier Guarantee Ledger.
```
