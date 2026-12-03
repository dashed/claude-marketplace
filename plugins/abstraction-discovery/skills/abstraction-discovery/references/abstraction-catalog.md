# Abstraction Catalog & Structural Enforcement

Reference for selecting candidate abstractions in **Stage 2** and encoding guarantees without introducing async teardown, deadlock, or API-ergonomics regressions in **Stage 4**.

## 1. Recurring Problem Classes → Candidate Abstractions (With Hazards)

Every candidate abstraction must be evaluated alongside its failure modes and rejected when it fails to displace existing complexity:

| Recurring problem | Candidate abstraction | Mechanism displaced (must delete) | Hazards & when **NOT** to use |
|---|---|---|---|
| **Inconsistent lifecycle flags** (`started`, `stopping`, `failed` booleans) | **Typed lifecycle state machine** (tagged union / enum) | Coordinated multi-boolean guards and impossible combination checks | Overkill for 2 independent flags that genuinely vary orthogonally (combinatorial enum explosion) |
| **Resource leaks & double releases** | **Ownership & scoped permits** (linear handle / RAII execute closure) | Caller `acquire`/`release` bookkeeping, shared counters, defensive cleanup | **Async `Drop` hazard**: synchronous `Drop` cannot `.await`; detached/async cleanup frees resources prematurely unless teardown is explicit (see [`permit_pool`](examples/permit_pool/scoped_permit_pool.spock)) |
| **Stale workers overwriting newer results** | **Generation tokens & fenced leases** | Time-based expiration checks and caller-side freshness guesses | Requires monotonic epoch source across restarts; fenced writes rejected at storage boundary can surprise callers lacking retry/abort handling |
| **Duplicate operations after retries** | **Idempotent command abstraction** (deterministic key + dedup log) | Ad-hoc caller "did I already run this?" queries and partial cleanup retries | Non-idempotent side effects inside command handlers, or unbounded dedup key retention without eviction/TTL |
| **Partial writes & inconsistent updates** | **Transactional boundary** (single commit/rollback unit) | Hand-rolled compensating rollback steps scattered across callers | Holding locks or DB transactions across network/RPC awaits creates contention and timeout cascades |
| **Conflicting cleanup implementations** | **Single lifecycle owner** (dedicated janitor / owner loop) | Duplicated teardown helpers, competing signal/timeout handlers | **Centralization deadlock/liveness hazard**: re-entrant callbacks into the owner, lock-ordering cycles, or unbounded command mailboxes |
| **Recovery logic scattered across modules** | **Reconciliation controller** (level-triggered converge-to-desired loop) | Edge-triggered repair patches inside every mutating endpoint | Needs bounded backoff, idempotent convergent steps, and liveness verification against oscillation/thrashing |
| **Missing authorization checks** | **Capability-based interface** (mint unforgeable capability token at check boundary) | Repeated caller-side `is_authorized()` checks in internal functions | Avoid deep token-threading boilerplate if only one top-level entry point crosses the trust boundary |
| **Unbounded background work** | **Bounded task supervisor** (structured concurrency + capacity cap + drain shutdown) | Detached fire-and-forget spawns, unbounded task lists, ad-hoc join handles | Deadlock when tasks spawned inside a full supervisor await completion of other tasks queued behind them |
| **Duplicated business rules** | **Canonical domain model** (parse-don't-validate constructor + single policy core) | Repeated defensive validation across handlers, jobs, and CLI paths | Avoid premature sharing across domains that evolve independently (incidental duplication vs true single rule) |
| **Incorrect operation ordering** | **Typestate & transition APIs** (consuming state transitions `Pending -> Active -> Closed`) | Runtime `assert!(phase == Active)` guards and uninitialized-field checks | **Typestate virality hazard**: awkward inside traits/collections, dynamic queues, or serde deserialization; prefer runtime enum state machines + unit tests when state varies dynamically at runtime |
| **Parallel implementations drifting apart** | **Shared contract & refinement mapping** (`Abstract` spec + `refines` checks) | Duplicated behavioural specs and manual cross-implementation parity audits | Only model the contract callers actually rely on; forcing two backends to share internal steps stalls legitimate backend differences |

## 2. Anti-Wrapper-Accretion Filter

Reject a proposed abstraction during **Stage 2** if any of these hold:

1. **Zero displacement:** all old state variables, caller guards, or cleanup paths remain alongside the new wrapper.
2. **Complexity relocation without reduction:** invariants just move into a generic/trait layer while total call-site obligations stay identical.
3. **Hidden failure path:** centralization replaces visible races with silent mailbox drops, blocking awaits inside destructors, or swallowed errors.
4. **Diagram-only simplification:** a coarse `statechart` view (`view.py`) hides states visually without eliminating any state, writer, or branch in the code/spec.

## 3. Rust Enforcement Appendix

When targeting Rust in **Stage 4**, pair verified models with compiler-enforced boundaries and runtime checks:

- **Unforgeable handles & exclusive ownership:**
  - Keep struct fields and constructors **private** to the owning module (`pub struct Permit { id: PermitId, _priv: () }`).
  - Omit `Clone` and `Copy` on permits, leases, and fenced capabilities; consume `self` by value on `release(self)` / `commit(self)` / `execute(self, f)` so double release fails to compile.
- **Scoped execution vs async `Drop`:**
  - Prefer scoped async execution (`pool.with_permit(op).await`) or explicit async teardown (`permit.drain().await`) over relying on `Drop` for async IO/lock/task drainage.
  - When a `Drop` fallback is kept solely as a synchronous safety net (for panic/cancel paths), mark the underlying slot as **draining/dirty** on synchronous drop and forbid reuse until explicit async recovery finishes — verified directly in [`examples/permit_pool/scoped_permit_pool.spock`](examples/permit_pool/scoped_permit_pool.spock).
- **Typestate vs enum state machine:**
  - Use typestate (`Conn<Disconnected>`, `Conn<Ready>`) when call sites follow static linear protocol flows.
  - Use a private-field **enum state machine** with consuming or `&mut self` methods when handles live in collections, reconnect dynamically, or serialize across boundaries.
- **Turn compilation failures into permanent regression tests:**
  - Add `compile_fail` doctests (or `trybuild` tests) proving that callers cannot construct forged handles, clone permits, or call release twice.
- **Bind runtime execution to the verified model:**
  - Emit transitions while holding the invariant boundary lock/monitor and assert every runtime trace via `spock_trace::check` with `--require-all-actions` and `--require-all-fields` (plus at least one `assert_diverges!` negative test), or `everystate conform -trace run.jsonl`.
