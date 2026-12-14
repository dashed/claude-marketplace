# abstraction-discovery Workflow Models

`abstraction-discovery` dogfoods both `statechart` and `spock` on its own 4-stage verification-guided redesign lifecycle:

1. **Diagnose & Gate**: model baseline symptoms with `statechart` (writer list, guard provenance, `Assume_*` probes) and take the early local-fix exit when symptoms do not warrant a new abstraction.
2. **Specify Intended Contract & Candidates**: model the intended caller-facing contract and attach a non-empty displacement ledger naming the exact flags, guards, writers, and caller checks removed (anti-wrapper-accretion gate).
3. **Verify Before Coding**: run `statechart` comparison, `spock` safety/`refines`/inductive proofs, liveness checks, and a mandatory mutation check. In the default propose-first mode, wait for explicit user approval before editing production code.
4. **Enforce, Delete, & Bind**: implement behind private fields/ownership boundaries, delete displaced machinery, bind guarantees via conformance/compile-fail tests and the 3-tier guarantee ledger — or, if blocked during enforcement, invalidate prior verification/approval and return to Stage 2.

## Verified Results

### 1. Statechart check (`Workflow.tla`)
- Spec & config: [`workflow/Workflow.tla`](workflow/Workflow.tla), [`workflow/Workflow.cfg`](workflow/Workflow.cfg), [`workflow/view.py`](workflow/view.py)
- Artifacts: [`workflow/Workflow-chart.mmd`](workflow/Workflow-chart.mmd), [`workflow/Workflow-report.md`](workflow/Workflow-report.md)
- Observed verdict: **`TLC reached 14 states and 23 steps. The chart draws 8 states and 10 arrows.`** (`The chart does not draw 7 steps that stay in one chart state.`), **`0` violations** across all 6 rules (`TypeOK`, `NoWrapperAccretion`, `NoUnverifiedEnforce`, `NoUnapprovedEditInDefaultMode`, `EnforcedMeansDeletedAndBound`, `NoDeadlock`).

### 2. Spock finite, unbounded proof, & mutation checks (`workflow.spock`)
- Spec: [`workflow/workflow.spock`](workflow/workflow.spock)
- Observed `spock check --no-cache notes/abstraction-discovery/workflow`: `3 models: 3 passed, 0 failed` (first run as `spock test`; re-checked with spock 0.16.0, `fb6b99b`, on 2026-12-11, with 0.17.0 on 2026-12-12, and with 0.18.0 on 2026-12-14: same result. Since 0.18.0 `spock test` runs `test` blocks, not models):
  - `bounded_check`: **`ok, 42 distinct`**, verifies safety + terminal states + `revision_monotonic` step property.
  - `unbounded_proof`: **`ok, proved 94/94 obligations`**, leaves `type Candidate;` unbound and proves `no_wrapper_accretion`, `no_unverified_enforce`, `fresh_approval_in_default_mode`, `enforced_means_deleted_and_bound`, and `revision_monotonic` across arbitrary candidate sets and unbounded revision counts (`spock prove --no-cache`: `94/94 obligations in 1.48 s`).
  - `bug_stale_approval`: **`ok, invariant(State::fresh_approval_in_default_mode)`** (`47 distinct states, depth 8`) — when `RESET_ON_REVISE = false` leaves `approved_flag` set across `enforce_blocked_revise`, a revised revision-2 candidate skips `AwaitApproval` and enters `Enforce` with stale revision-1 approval.

## Re-run Commands

```sh
rm -rf /tmp/ad-workflow-out
uv run --no-config --quiet --script plugins/statechart/skills/statechart/scripts/statechart.py \
  notes/abstraction-discovery/workflow/Workflow.tla \
  --view notes/abstraction-discovery/workflow/view.py \
  --out /tmp/ad-workflow-out

spock check --no-cache notes/abstraction-discovery/workflow
spock prove --no-cache notes/abstraction-discovery/workflow/workflow.spock --model unbounded_proof
```
