---
name: abstraction-discovery
license: MIT
description: "Orchestrate `statechart` and `spock` to discover, verify, and enforce higher-level abstractions that eliminate entire classes of bugs rather than adding piecemeal guards. Use when multiple bugs share common state/lifecycle coupling, multiple writers or cleanup paths contend on one resource, callers repeatedly enforce protocol invariants manually, parallel implementations drift, or the user asks for verification-guided redesign or refinement-based simplification. Defaults to propose-and-verify before editing code. Not for simple one-off patches, pure TLA+ diagramming (`statechart`), standalone `.spock` checking (`spock`), or interactive HTML explainers (`code-walkthrough`)."
---

# Abstraction Discovery

Verification is wasted if it only validates a fragile design guard by guard. Use `statechart` to expose where state, writer, and guard complexity live, use `spock` to verify that a deeper abstraction preserves intended behavior across finite and unbounded regimes, and enforce that abstraction in types, ownership, and module boundaries while **deleting** the machinery it replaces.

> Ask before patching: *What abstraction makes this entire class of bugs impossible to express, rather than adding another conditional guard?*

## Trigger Threshold & Early Exit

Invoke this workflow only when code shows structural symptom signals — typically **at least one** of:

- **Shared-state coupling (`>= 2` related bugs)** across retries, cancellation, concurrency, or recovery paths.
- **Distributed writers/cleaners (`>= 2`)** mutating the same counter, lifecycle flags, lock, or cleanup path.
- **Caller-enforced protocol invariants**, where every caller must remember to check preconditions, acquire/release in order, fence stale work, or reconcile partial updates.
- **Drifting parallel implementations** that must obey the same state transitions and safety contract.

**Early exit gate:** If Stage 1 diagnosis shows the issue is isolated and a 5-line local fix is simpler and safer than introducing a new abstraction, **stop**, recommend the local fix, and do not force a redesign.

## Default Mode

By default, operate in **Propose & Verify first** mode: complete **Stages 1–3**, present the verified candidate design, before/after comparison, and **Displacement Ledger**, and **stop for explicit user approval** before editing production code (Stage 4). Proceed straight through Stage 4 only when the user explicitly requests end-to-end implementation.

## References

| Reference | Read when you need |
|---|---|
| [references/abstraction-catalog.md](references/abstraction-catalog.md) | 12 recurring problem → candidate abstraction patterns paired with failure hazards (async `Drop`, centralization deadlocks, typestate friction) and the Rust Enforcement Appendix |
| [references/evaluation-and-handoff.md](references/evaluation-and-handoff.md) | Before/after comparison scorecard, Displacement Ledger template, 3-Tier Guarantee Ledger template, reusable agent prompt, and hand-off checklist |
| [references/examples/permit_pool/README.md](references/examples/permit_pool/README.md) | Complete runnable before/after worked example (`BeforePool.tla` → `abstract_pool.spock` → `scoped_permit_pool.spock`) |

*(The skill's own 4-stage workflow is dogfooded and verified in the repo at `notes/abstraction-discovery/` via `Workflow.tla` and `workflow.spock`.)*

## Four-Stage Gated Workflow

### Stage 1 — Diagnose & Gate (`statechart`)

Delegate baseline modeling to the **`statechart`** skill in a scratch directory outside the repo:

1. **Inventory reality first:** write a per-variable writer list and cite guard provenance for every restricting condition; isolate unverified environmental checks as `Assume_*` operators so `statechart` runs sensitivity checks and exposes hidden assumptions.
2. **Visualize complexity:** inspect reachable states, duplicated transitions, non-atomic gaps, and shortest bug paths across retries, timeouts, crashes, and cancellation.
3. **Apply the Early Exit Gate:** if no systemic coupling, distributed writers, or caller-enforced protocol exists, propose the minimal local fix and stop.

### Stage 2 — Specify Intended Contract & Candidates

Never blindly lock in bugs of the existing code (`Statechart` bug paths often expose a flawed implicit contract). Consult [references/abstraction-catalog.md](references/abstraction-catalog.md), then:

1. **Specify the intended caller contract (`Abstract`)** — e.g. an abstract `.spock` module (`spec main`) defining only the state and guarantees callers actually need (typically `<= 5` core states/relations), intentionally omitting internal bookkeeping and buggy recovery states.
2. **Propose 1–2 concrete candidate abstractions (`Impl`)** that collapse independent flags, centralize ownership, eliminate invalid states, or turn distributed accounting into localized Linear/RAII/Typestate/Reconciliation interfaces.
3. **Require a Displacement Ledger** (see [references/evaluation-and-handoff.md](references/evaluation-and-handoff.md)): name the **exact existing state fields, guards, writers, and call-site checks that will be deleted**. Refuse zero-displacement wrappers that leave the old state and guards intact.

### Stage 3 — Verify Before Coding (`statechart` + `spock`)

Verify candidates before touching production code:

1. **Structural comparison (`statechart`):** model the candidate alongside the baseline under the same rules; verify fewer independent states/writers and clearer ownership without simply hiding states in `view.py`.
2. **Behavioral refinement & safety (`spock`):**
   - Run finite symmetric refinement (`refines = [abstract::main via State::as_abstract]`) to confirm the candidate implements the intended caller contract rather than drifting or preserving bugs.
   - Run `spock prove` on an unbounded model where relational encoding allows (prefer `Set<(A, B)>` / EPR formulas so `spock prove` stays fast and avoids partial-map / abstract-sort `unknown`s), or `spock check --symbolic --depth N` for large thresholds and arithmetic.
   - Remember: `spock check --symbolic` and `spock prove` use **mathematical unbounded `Int`**, never machine 64-bit wrapping/saturation; model overflow bounds, wrapping, or saturation explicitly before claiming integer arithmetic is verified.
   - When `spock prove` fails, distinguish all **4 CTI triage outcomes** before deciding whether to revise the design or strengthen `inductive`: (1) reachable safety bug, (2) reachable false `inductive` helper, (3) `unreachable within N steps` (unresolved beyond depth `N`, NOT proven impossible), and (4) genuinely unreachable CTI.
3. **Deadlock, cancellation, & liveness check:** `spock prove` and `--symbolic` skip deadlock and liveness (`Temporal`) rules. Explicitly verify on finite models (with `statechart` or `spock check` without `symmetry`) that centralization introduces no deadlock, lock-ordering cycle, starvation, or stuck cancellation-drain state.
4. **Mandatory mutation check:** break the candidate design on purpose (e.g., `const NAIVE_DROP = true; expect = invariant(...)`) to verify the safety and refinement checks actually fail (`expect` graded by `spock check`).
5. **Approval Gate:** in default mode, present the candidate(s), before/after metrics, Displacement Ledger, and verification results, and **wait for user approval** before editing code.

### Stage 4 — Enforce, Delete, & Bind

Carry out implementation incrementally once approved (avoid big-bang rewrites):

1. **Encode guarantees at the boundary:** use private fields, non-`Clone`/linear handles, sealed enums, or typestate APIs so invalid states and caller ordering bugs fail to compile or fail centrally. Account for async teardown vs `Drop`, contention, and API ergonomics (see [references/abstraction-catalog.md](references/abstraction-catalog.md)).
2. **Delete displaced machinery:** actually remove every field, flag, duplicate cleaner, and redundant caller guard listed in the Displacement Ledger. Verify net deletion in `git diff`.
3. **If implementation hits an unexpected constraint:** stop, revise the candidate design back in **Stage 2**, **invalidate** the earlier verification and approval, re-verify in **Stage 3**, and obtain fresh approval before continuing.
4. **Bind model to code & record the 3-Tier Guarantee Ledger:** add negative / compile-fail tests (`trybuild`, `compile_fail` doctests), runtime conformance tests (`spock_trace` with `--require-all-actions --require-all-fields` or `everystate conform -trace`), and fault/cancellation tests. Deliver the **3-Tier Guarantee Ledger** from [references/evaluation-and-handoff.md](references/evaluation-and-handoff.md) separating **structurally enforced**, **runtime-checked / traced**, and **model-only / assumed** claims.

## Cross-Routing

- **Only deleting redundant guards, derived state, dead branches, excessive locks, or premature abstractions** (without designing a new ownership abstraction): hand off to **`implementation-simplification`**.
- **Only diagnosing / visualizing a TLA+ system** (without redesigning an abstraction): hand off to **`statechart`**.
- **Only authoring/proving `.spock` specs or checking runtime traces**: hand off to **`spock`**.
- **Documenting the verified before/after redesign for reviewers**: hand off to **`code-walkthrough`**.
