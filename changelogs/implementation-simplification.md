# Changelog - implementation-simplification

All notable changes to the implementation-simplification skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.0.4] - 2026-12-14

### Changed
- `references/examples/redundant_guards/README.md`: re-checked with spock 0.18.0. All `7/7` models pass with the same counts.

## [1.0.3] - 2026-12-12

### Changed
- `references/examples/redundant_guards/dispatch_simplify.spock` writes its closures as `fn(..) { .. }`, which spock 0.17.0 requires. All `7/7` models pass with the same counts.

## [1.0.2] - 2026-12-11

### Changed
- `references/examples/redundant_guards/README.md` runs `spock check`, which replaced `spock test` in spock 0.14.0. All `7/7` models pass with spock 0.16.0, with the same counts.

## [1.0.1] - 2026-12-08

### Fixed
- `references/examples/redundant_guards/dispatch_simplify.spock` writes "there is" as `exists`, which spock `main` requires (a Boolean `any` is an error there). All `7/7` models pass with the same results.

## [1.0.0] - 2026-12-03

### Added
- `implementation-simplification` skill (`SKILL.md`) uniting `statechart` (`Assume_*` sensitivity, `--witness` discovery) and `spock` (3-Part Redundancy Proof: reachability witness, guard-implication / `refines` / `--symbolic` proof, and Boundary & Fault Provenance Audit, plus mandatory negative controls) for subtractive simplification across any language, defaulting to propose-and-verify with Trivial Local Exit (Level 0–1) and escalation to `abstraction-discovery` when callers still hold raw mutable state.
- `references/simplification-catalog.md` (11 complexity signals → subtractive deletions paired with hazards and Anti-False-Simplification Filter), `references/subtractive-verification.md` (4-level verification ladder, `statechart` discovery, Spock 3-Part Redundancy Proof, 4-outcome CTI triage, machine-int bounds, and trace conformance binding), and `references/evaluation-and-handoff.md` (Before/After Simplification Scorecard, Deletion Ledger, 3-Tier Guarantee Ledger, hand-off checklist, and reusable prompt).
- Runnable worked example under `references/examples/redundant_guards/` (`BeforeDispatch.tla` `14` states / `25` steps probing `Assume_GuardNotDone`, `Assume_GuardActiveShadow`, and `Assume_GuardWorkerIdle`; `dispatch_contract.spock` proving `15/15` obligations; `dispatch_simplify.spock` passing `6/6` models including `implication_unbounded_proof` `33/33`, `simplified_refines_contract`, `simplified_liveness`, `simplified_unbounded_proof` `35/35`, `witness_complete_reachable`, and `negative_control_unsafe_delete_g3`).
- Dogfooded workflow verification in `notes/implementation-simplification/` (`workflow.spock` passing `5/5` models including `bounded_check` `52` distinct, `unbounded_proof` `169/169` obligations, `bug_vacuous_delete`, `bug_unmodeled_boundary_delete`, and `bug_stale_approval`).
