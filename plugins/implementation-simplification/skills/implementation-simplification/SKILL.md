---
name: implementation-simplification
license: MIT
description: "Systematically simplify implementations by removing redundant guards, derived/shadow state, dead branches, excessive synchronization, duplicate helpers, unnecessary intermediate states, shallow wrappers, and premature abstractions using subtractive verification with `statechart` and `spock` (falling back to compiler/tests only for trivial local dead code). Defaults to propose-and-verify with a Deletion Ledger before editing code. Use when asked to simplify a module, delete unnecessary production code, challenge defensive guards or locks, consolidate duplicate implementations, or flatten over-engineered abstractions. Not for designing new higher-level ownership abstractions (`abstraction-discovery`), pruning or deduplicating test suites (`test-audit`, `test-sloc-cut`), standalone TLA+ charts (`statechart`), standalone `.spock` checking (`spock`), or interactive HTML explainers (`code-walkthrough`)."
---

# Implementation Simplification

Complexity often accumulates defensively: a guard added after an incident, a shadow boolean tracking what a primary collection already records, a wrapper preserving an obsolete abstraction, or an extra lock added out of caution. Subtractive simplification eliminates machinery that no longer earns its keep — **and proves with `statechart` and `spock` that removing it cannot violate intended behavior**.

> Ask before keeping machinery: *What breaks if this guard, state variable, lock, branch, or wrapper is deleted — and can we prove it with `statechart` and `spock`?*

## Default Mode & Routing Gates

- **Default Mode (Propose & Verify first):** Complete **Stages 1–3**, present the before/after comparison, verified proofs, and **Deletion Ledger**, and **stop for explicit user approval** before editing production code (Stage 4). Proceed straight through Stage 4 only when the user explicitly asks for end-to-end changes.
- **Trivial Local Exit (Level 0–1):** Compiler-flagged unreachable code, unused parameters, trivial inlineable helpers, or pure local expression cleanup → verify via compiler/typechecker, linter, and unit/differential tests without formal specs.
- **`statechart` + `spock` Default (Level 2–3):** Whenever deletion candidates touch mutable or derived state, defensive guards, locks/coordination, retry/recovery logic, intermediate lifecycle phases, or cross-module contracts, actively apply **`statechart`** (to discover redundant guards via `Assume_*` sensitivity, unreachable states, and collapsible transitions) and **`spock`** (for guard-implication proofs, unbounded safety invariants, behavioral refinement, liveness, and runtime trace conformance).
- **Escalation Gate:** If a guard or repeated check *cannot* be safely deleted because callers hold raw mutable state or manually enforce protocol ordering, stop deleting symptoms and escalate to **`abstraction-discovery`**.

## References

| Reference | Read when you need |
|---|---|
| [references/simplification-catalog.md](references/simplification-catalog.md) | 11 complexity signals → concrete deletions/consolidations paired with deletion hazards and the Anti-False-Simplification Filter |
| [references/subtractive-verification.md](references/subtractive-verification.md) | Using `statechart` (`Assume_*`, `--witness`) to find deletion candidates, Spock's 3-Part Redundancy Proof, 4-outcome CTI triage, machine-int bounds, negative controls, and conformance binding |
| [references/evaluation-and-handoff.md](references/evaluation-and-handoff.md) | Before/After Simplification Scorecard, Deletion Ledger template, 3-Tier Guarantee Ledger, Stage 4 hand-off checklist, and reusable prompt |
| [references/examples/redundant_guards/README.md](references/examples/redundant_guards/README.md) | Runnable worked example (`BeforeDispatch.tla` → `dispatch_contract.spock` → `dispatch_simplify.spock`) proving 2 redundant guards + shadow state removable while catching unsafe deletion of a load-bearing guard |

*(This skill's own 4-stage gated workflow is formally verified in the repo at `notes/implementation-simplification/` via `workflow.spock`.)*

## Four-Stage Gated Workflow

### Stage 1 — Inventory & Discover (`statechart`)

1. **Inventory reality:** List mutable & derived state variables, every writer/cleaner, every defensive guard (with code provenance), synchronization primitives, branches, duplicated helpers, and shallow indirection layers.
2. **Distinguish safety from structure:** Ask for every mechanism: *Without this, which unintended observable outcome occurs?* If nothing observable breaks, mark it as a deletion candidate; if eliminating the guard requires redesigning ownership first, escalate to `abstraction-discovery`.
3. **Discover candidates with `statechart`:** When code has state, concurrency, or multi-step transitions, write a faithful baseline TLA+ model in a scratch folder outside the repo and tag suspect defensive guards in positive guard position as `Assume_*` operators (`Assume_GuardX == ...`). Run `statechart` so:
   - Single and combined `Assume_*` relaxation reruns flag guards whose removal breaks zero rules.
   - Reachable graphs and `--witness` probes reveal dead branches and unnecessary intermediate states.
   - *Take the Trivial Local Exit* if inventory confirms pure local/stateless code where compiler, linter, and unit tests suffice.

### Stage 2 — Establish Intended Contract & Candidates

Never blindly lock in bugs of the baseline code (`statechart` traces often expose defective defensive paths).

1. **Specify the intended observable contract:** Define what callers actually depend on (in prose/types for Level 0–1, or as an abstract `.spock` `spec main` contract in Level 2–3), intentionally excluding internal shadow state and dead defensive branches.
2. **Propose subtractive candidates:** Prefer deleting guards/state/locks/branches, computing derived facts on demand, consolidating duplicates, and flattening shallow wrappers or premature abstractions — incrementally rather than via big-bang rewrites.
3. **Draft the Deletion Ledger** ([references/evaluation-and-handoff.md](references/evaluation-and-handoff.md)): Name the exact guards, state fields, locks, branches, or abstractions being deleted and why the contract remains safe without them. Reject zero-deletion "cleanups" or changes that merely offload invariants onto callers.

### Stage 3 — Subtractive Verification (`spock` + `statechart`)

A mutation surviving a finite run is never enough to justify deletion. Require the **3-Part Redundancy Proof** (details and `.spock` templates in [references/subtractive-verification.md](references/subtractive-verification.md)):

1. **Reachability witness (non-vacuity):** Prove the guarded site or branch is actually reachable (`statechart --witness` or a `spock` reachability `expect = invariant(...)`), preventing vacuous passes on dead transitions.
2. **Implication or refinement proof (`spock`):**
   - For redundant guards, prove directly with `spock prove` (relational EPR) or `spock check --symbolic --depth N` that reaching the site already implies the guard (`at_site ==> guard_holds`).
   - For structural simplification (deleting shadow state, locks, or intermediate phases), toggle mechanisms off via constants (`const KEEP_X: Bool`) and verify `refines = [contract::main via State::as_contract]` plus `spock prove` / `--symbolic` invariants.
   - Model overflow bounds, wrapping, or saturation explicitly when integer arithmetic is involved (`spock` `Int` is mathematical unbounded `Int`).
   - On `spock prove` failures, triage all **4 CTI outcomes** cleanly (reachable bug, reachable false `inductive` helper, bounded unresolved CTI, or genuinely unreachable CTI).
   - Check deadlock and `Temporal` liveness on finite models without `symmetry` (`spock prove` and `--symbolic` skip liveness and deadlock).
3. **Boundary & fault provenance audit:** Confirm from code writers and `Assume_*` scope that the deleted guard does not protect an unmodeled external caller, FFI boundary, malformed deserialization, crash/restart, lock poisoning, or memory-ordering hazard.
4. **Mandatory negative control & Approval Gate:** Confirm at least one intentionally unsafe deletion fails verification (`expect = invariant(...)`). In default mode, present the scorecard, Deletion Ledger, and proof results, and **wait for user approval** before editing code.

### Stage 4 — Delete, Measure, & Bind

Carry out deletions incrementally once approved:

1. **Delete cleanly:** Remove every guard, shadow field, lock, branch, or wrapper in the Deletion Ledger rather than keeping deprecated shims alongside it.
2. **Invalidate on unexpected constraints:** If implementation hits an unmodeled dependency or caller assumption, stop, return to Stage 2, **invalidate** prior verification and approval, and re-verify the revised plan before continuing.
3. **Measure & bind to code:** Compare before/after complexity using the scorecard ([references/evaluation-and-handoff.md](references/evaluation-and-handoff.md)), run test and mutation checks, add runtime trace conformance (`spock_trace` with `--require-all-actions --require-all-fields` or `everystate conform -trace`) where applicable, and report the **3-Tier Guarantee Ledger**.

## Cross-Routing

- **Eliminating classes of bugs via new ownership, typestate, or capability abstractions:** hand off to **`abstraction-discovery`**.
- **Standalone TLA+ statecharts or `Assume_*` / `--witness` visualization:** hand off to **`statechart`**.
- **Standalone `.spock` authoring, proofs, or runtime trace validation:** hand off to **`spock`**.
- **Auditing low-value tests or pruning/deduplicating test suites:** hand off to **`test-audit`** or **`test-sloc-cut`**.
- **Documenting verified simplifications in an interactive HTML explainer:** hand off to **`code-walkthrough`**.
