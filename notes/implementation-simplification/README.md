# `implementation-simplification` Workflow Models

`implementation-simplification` dogfoods `spock` on its own 4-stage subtractive verification lifecycle in [`workflow/workflow.spock`](workflow/workflow.spock):

1. **Inventory & Discover**: classify scope, exit early to `DoneLocalExit` for trivial compiler/lint/test cleanups, escalate to `DoneEscalated` (`abstraction-discovery`) when deletion requires stronger ownership boundaries, or enter `Contract` with `needs_formal = true`.
2. **Contract & Deletion Ledger**: specify the intended observable contract (`dispatch_contract`-style `spec main`), draft a non-empty Deletion Ledger, and prepare candidate challenges.
3. **3-Part Redundancy Proof & Negative Control (`Verify` → `AwaitApproval` / `Delete`)**: require a non-vacuous reachability witness (`REQUIRE_WITNESS`), implication/refinement proofs plus negative control, and unmodeled-boundary audit (`REQUIRE_BOUNDARY_AUDIT`). In default propose-first mode (`!auto_implement`), stop at `AwaitApproval` for explicit approval.
4. **Delete, Measure, & Bind**: execute deletions and measure net complexity — or invalidate prior verification and approval on rework (`RESET_ON_REVISE`, `revision` incremented) before returning to `Contract`.

## Verified Results

Observed `spock check --no-cache notes/implementation-simplification/workflow`: **`5 models: 5 passed, 0 failed (1.07 s)`** (first run as `spock test`; re-checked with spock 0.16.0, `fb6b99b`, on 2026-12-11, with 0.17.0 on 2026-12-12, and with 0.18.0 on 2026-12-14: same result. Since 0.18.0 `spock test` runs `test` blocks, not models):

- `bounded_check`: **`ok (52 distinct, 0.02 s)`** — checks all 5 safety invariants (`no_vacuous_deletion`, `no_unverified_deletion`, `no_unmodeled_boundary_deletion`, `fresh_approval_in_default_mode`, `deleted_means_measured`), `revision_monotonic`, terminal states, and `deadlock = true` for `revision <= 2`.
- `unbounded_proof`: **`ok (proved 169/169 obligations, 1.07 s)`** (`spock prove`: **`169/169 obligations in 0.70 s`**) — leaves `type Target;` unbound and proves all 5 safety invariants plus `revision_monotonic` inductively across arbitrary `Target` domains and unbounded `revision` counts.
- `bug_vacuous_delete`: **`ok (invariant(State::no_vacuous_deletion), 0.02 s)`** — disabling `REQUIRE_WITNESS = false` allows deletion without a reachability witness.
- `bug_unmodeled_boundary_delete`: **`ok (invariant(State::no_unmodeled_boundary_deletion), 0.02 s)`** — disabling `REQUIRE_BOUNDARY_AUDIT = false` allows deleting guards protecting unmodeled boundaries.
- `bug_stale_approval`: **`ok (invariant(State::fresh_approval_in_default_mode), 0.02 s)`** — disabling `RESET_ON_REVISE = false` lets a revised revision-2 deletion skip `AwaitApproval` using stale revision-1 approval.

## Re-run Commands

```sh
spock check --no-cache notes/implementation-simplification/workflow
spock prove --no-cache notes/implementation-simplification/workflow/workflow.spock --model unbounded_proof
```
