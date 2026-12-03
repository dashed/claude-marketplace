# Evaluation Metrics, Displacement Ledger, & Hand-Off

Scorecards and templates for comparing baseline vs proposed designs (**Stages 2–3**) and delivering an honest **Stage 4** hand-off.

## 1. Before / After Architecture Comparison Matrix

Compare the faithful baseline (`Before`) against the proposed abstraction (`After`). Treat these as architectural **indicators**, not rigid rules (for instance, a supervisor may add one bounded internal queue state while deleting five caller-side flags and three competing cleanup handlers):

| Criterion | Desired direction | Before (baseline) | After (candidate) | Evidence / Notes |
|---|---|---|---|---|
| **Independent mutable state variables** | Decrease | Count variables / flags | Count remaining variables | Include internal pool/owner variables |
| **Writers / cleaners of shared state** | Decrease (often `N -> 1`) | List code writers per var | Single owner / controlled transitions | Name every writer deleted |
| **Invalid representable states** | Decrease (ideally `0`) | Cross-product of inconsistent flags | States disallowed by types/ownership | Distinguish type-excluded vs runtime-checked |
| **Duplicated policy/recovery paths** | Decrease | Count copies | Canonical implementation or shared contract | Include retry/cleanup duplicates |
| **Public interface surface & caller obligations** | Decrease | Preconditions every caller must check | Narrow entry points + unforgeable capabilities | Check call-site ergonomics carefully |
| **Cross-module correctness assumptions** | Decrease | Hidden ordering/timing protocols | Localized module invariants | Pair with `Assume_*` sensitivity reruns |
| **Liveness, contention, & cancellation behavior** | Maintain or improve | Deadlock / drain / cancellation properties | Explicit `Temporal` / `leads_to` / deadlock verdict | Verify no lock-order cycles or blocking `Drop` |
| **Verified safety properties** | Maintain or increase | `statechart` / `spock` baseline results | `refines` + `spock prove` / `--symbolic` + mutant check | Cite exact model names and obligation counts |
| **Unverified / unjustified model assumptions** | Decrease | Listed `Assume_*` / `assumptions` | Remaining explicit assumptions | Must have refusal probe verdict or disclosure |
| **Migration cost & incremental strangler path** | Keep bounded | — | Steps to adopt incrementally without rewrite | Reject high-risk all-at-once rewrites when incremental steps exist |

## 2. Displacement Ledger Template

Required in **Stage 2** before Stage 3 verification counts as approved (if every "Deleted / Removed" column is empty, reject as wrapper accretion):

| Target Area | Removed Field / Guard / Writer / Duplicate Path | Replaced By | Structural Reason It Is Now Impossible |
|---|---|---|---|
| *Example: Pool accounting* | `in_use: usize`, caller `if in_use < cap`, `CancelForgetsRelease`, `DoubleReleaseOnCleanup` | `PermitPool` private state + linear `Permit` handle + explicit `draining` transition | Callers cannot decrement counters or reuse handles without pool transition |

## 3. Three-Tier Guarantee Ledger Template

Required in every **Stage 4** hand-off so model proofs are never blurred with production code proofs:

| Property / Contract | Tier | Verification / Enforcement Mechanism | Remaining Gap or Assumption |
|---|---|---|---|
| `<Invariant / Ordering>` | **Structurally enforced** | Private fields / non-`Clone` linear handle / typestate (`compile_fail` test names) | e.g. unsafe code inside FFI module excluded |
| `<Transition / Error path>` | **Runtime-checked / traced** | `spock_trace` / `everystate conform -trace` (`--require-all-actions`, `--require-all-fields`), fault/cancel integration test | e.g. finite trace inputs covered |
| `<General bound / liveness>` | **Model-only / assumed** | `spock prove` (`N/N` obligations) / `statechart` (`M` states) / refusal probe status | Explicit statement of what connects model step to code boundary |

## 4. Stage 4 Hand-Off Checklist

Before concluding a verification-guided redesign:

- [ ] Stage 1 baseline `statechart` model included writer lists, guard provenance, and `Assume_*` checks (and justified passing the Trigger Threshold vs Early Exit).
- [ ] Intended contract was modeled directly (bugs removed rather than preserved under `refines`).
- [ ] Candidate passed `statechart` + `spock` checks (`refines` / `spock prove` / `--symbolic`), explicit deadlock/cancellation/liveness checks, and a **red mutation test** (`expect = invariant(...)`).
- [ ] Any rework during Stage 4 invalidated prior verification and user approval before re-entering enforcement.
- [ ] `git diff` confirms actual **deletion** of displaced fields, duplicate cleaners, and redundant caller guards listed in the Displacement Ledger.
- [ ] Compile-fail / negative tests and runtime trace conformance (`spock_trace` / `everystate conform`) cover the implemented abstraction.
- [ ] Hand-off reports the complete **3-Tier Guarantee Ledger** honestly.

## 5. Reusable Agent Prompt Template

Paste into task prompts or project rules when requesting verification-guided redesign directly:

```markdown
Investigate opportunities to introduce higher-level abstractions that eliminate entire
classes of problems rather than fixing individual symptoms.

Follow `abstraction-discovery` (`statechart` + `spock`):
1. Diagnose baseline behavior with `statechart` (writer lists, guard provenance,
   `Assume_*` probes). Exit early with a local fix if no systemic coupling or
   caller-enforced protocol exists.
2. Specify the intended caller contract (`Abstract`), propose 1-2 candidate
   abstractions, and write a concrete Displacement Ledger listing every field,
   guard, writer, and caller check that will be deleted (no zero-displacement
   wrappers).
3. Verify before coding: compare baseline vs candidate (`statechart`), prove
   refinement and unbounded/symbolic invariants (`spock` — explicitly modeling
   machine-integer bounds/wrapping/saturation and distinguishing all 4 CTI triage
   outcomes), verify deadlock/liveness/cancellation drain, and run a failing
   mutation test. Present the proposal for approval before editing code unless
   asked for end-to-end changes.
4. Enforce incrementally in types/ownership/boundaries, delete the displaced code,
   bind code to model with compile-fail tests and trace conformance (`spock_trace`
   or `everystate conform`), and report the 3-Tier Guarantee Ledger.
```
