# Changelog - abstraction-discovery

All notable changes to the abstraction-discovery skill in this marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [1.0.4] - 2026-12-14

### Changed
- `references/examples/permit_pool/README.md`: re-checked with spock 0.18.0. All `5/5` models pass with the same counts.

## [1.0.3] - 2026-12-12

### Changed
- `references/examples/permit_pool/scoped_permit_pool.spock` writes its closures as `fn(..) { .. }`, which spock 0.17.0 requires. All `5/5` models pass with the same counts.

## [1.0.2] - 2026-12-11

### Changed
- `SKILL.md` and `references/examples/permit_pool/README.md` run `spock check`, which replaced `spock test` in spock 0.14.0. All `5/5` models pass with spock 0.16.0, with the same counts.

## [1.0.1] - 2026-12-03

### Added
- Cross-link under `## Cross-Routing` in `SKILL.md` to `implementation-simplification` for pure subtractive deletion of redundant guards, derived state, dead branches, locks, or premature abstractions without introducing a new abstraction.

## [1.0.0] - 2026-12-02

### Added
- `abstraction-discovery` orchestrator skill (`SKILL.md`) uniting `statechart` and `spock` for verification-guided redesign: trigger threshold with early local-fix exit, default propose-and-verify mode before editing code, 4-stage gated workflow (`Diagnose & Gate` → `Specify Intended Contract & Candidates` → `Verify Before Coding` → `Enforce, Delete, & Bind`) with revision/approval invalidation on rework and mandatory mutation checks.
- `references/abstraction-catalog.md` (12 recurring-problem → candidate-abstraction patterns paired with failure hazards such as async `Drop`, centralization deadlocks, and typestate friction, plus anti-wrapper-accretion filter and Rust Enforcement Appendix) and `references/evaluation-and-handoff.md` (Before/After Comparison Matrix, Displacement Ledger, 3-Tier Guarantee Ledger, hand-off checklist, and reusable prompt template).
- Runnable before/after worked example under `references/examples/permit_pool/` (`BeforePool.tla` reaching `28` states / `63` steps and breaking `NoUnderflow`, `CounterMatchesActive`, `WithinCapacity`; `abstract_pool.spock` proving `8/8` obligations; `scoped_permit_pool.spock` passing `finite_refines`, `finite_liveness`, `unbounded_proof` `32/32` obligations, and `mutation_naive_drop`).
- Dogfooded workflow verification in `notes/abstraction-discovery/` (`Workflow.tla` `14` states / `23` steps with `6/6` holding rules; `workflow.spock` passing `bounded_check`, `unbounded_proof` `94/94` obligations, and `bug_stale_approval`).
