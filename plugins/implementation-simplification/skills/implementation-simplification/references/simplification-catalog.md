# Simplification Catalog & Anti-False-Simplification Filter

Reference for identifying concrete deletion targets in **Stage 1–2** while avoiding unsafe deletions that strip away boundary defenses or silently push obligations onto callers.

## 1. Complexity Signals → Subtractive Simplifications (With Hazards)

Every candidate simplification must name what gets deleted and verify the mechanism is genuinely redundant across all reachable behaviors and real-world boundaries:

| Complexity signal | Simplification (what to delete) | Proof / check needed | Deletion hazards & when **NOT** to delete |
|---|---|---|---|
| **Redundant defensive guards** | Delete `if` / `assert!` / `require` checks already guaranteed by reaching the call site | **Reachability witness** + **`spock` implication proof** (`at_site ==> guard`) + boundary audit | Guard may actually defend unmodeled external/FFI input, deserialized stale data, or a future public caller; if callers *can* violate it, escalate to `abstraction-discovery` |
| **Independent derived / shadow state** | Delete mirror booleans, `active_*` sets, cached counts; compute from single source of truth | Model **equality invariant** (`shadow == f(primary)`), prove via `spock prove`, then project & verify `refines` without it | Hot-path $O(1)$ lookup intentionally caching an $O(N)$ scan — keep when measured latency requires indexing, and instead verify single-writer consistency |
| **Duplicate implementations** | Delete divergent copy and route callers to one canonical implementation | Verify equivalence / shared `contract::main` refinement (`refines`) + differential tests | Incidental duplication where two domain policies share shape temporarily but evolve under separate rules |
| **Unreachable / dead branches** | Delete impossible match arms, legacy error handlers, and fallback branches | `statechart --witness` / `spock` reachability `expect` + boundary provenance check | Branch looks dead in nominal model only because crash, timeout, retry, or wire-format skew was omitted |
| **Excessive synchronization** | Remove redundant mutexes, nested locks, or memory barriers under a single owner / thread confinement | Model concurrent interleavings in `statechart`/`spock`; prove race freedom without inner lock + check lock-order / deadlock | Lock actually guards interior mutability, signal handler re-entrancy, or concurrent FFI callbacks |
| **Unnecessary intermediate states** | Collapse transitive setup/teardown phases that carry no observable intermediate behavior | Check observable stutter-equivalence via `refines` + verify cancellation/crash recovery doesn't need the split point | Intermediate phase represents a real async suspension boundary, durable commit point, or cancellation drain (`draining` before free) |
| **Overgeneralized interfaces** | Remove unused type parameters, strategy traits, config flags, and option branches with one concrete caller | Audit all repo + downstream callers; keep observable behavior unchanged across remaining call sites | Public library / plugin SPI explicitly supporting external implementations outside the workspace |
| **Defensive recovery logic** | Remove repair loops/fallbacks only after verifying the root failure path is dead or eliminated | Prove root-cause transition unreachable (`statechart`/`spock`), or keep repair if external faults can still trigger it | Transient network/disk/crash recovery still needed in production even though happy-path model never corrupts state |
| **Unnecessary indirection / wrappers** | Inline pass-through functions, trivial delegating adapters, and single-use wrapper structs | Trace hop / signature chain + verify identical types/visibility boundaries after inlining | Boundary wrapper intentionally hides private fields (`abstraction-discovery`) or breaks dependency cycles |
| **Duplicated error handling / mapping** | Consolidate repeated error translation and partial cleanup arms into one canonical exit path | Prove all callers handle unified error contract identically; preserve observable status/exit codes | Distinct callers genuinely require different fallback semantics, telemetry tags, or retry classifications |
| **Premature abstractions** | Replace single-use generics, plugin registries, or visitor hierarchies with direct concrete code | Compare SLOC, branches, indirection hops, and call-site readability while preserving public contract | Abstraction actually isolates an active hardware/OS/backend variance boundary tested in CI |

## 2. Anti-False-Simplification Filter

Refuse a proposed simplification in **Stage 2–3** if any of these hold:

1. **Zero deletion ("cleanup accretion"):** A new helper or unified function is added, but the old guards, shadow fields, or legacy branches remain active beside it.
2. **Vacuous proof pass:** `spock` / `statechart` confirms an invariant holds after deleting a guard only because the guarded action or failure scenario was never reachable in the model (missing **reachability witness**).
3. **Unmodeled boundary deletion:** A defensive check was removed solely because the formal model omitted untrusted callers, malformed persistence/wire bytes, FFI calls, lock poisoning, or async cancellation.
4. **Caller-offloaded invariant:** Complexity disappeared from the callee only because callers must now remember preconditions (`caller must ensure X before calling`). Escalate to **`abstraction-discovery`** if the interface must enforce it structurally.
5. **Diagram-only simplification:** Simplifying `statechart` `view.py` projection labels to merge states visually without eliminating any state variable, branch, or guard in production code.
