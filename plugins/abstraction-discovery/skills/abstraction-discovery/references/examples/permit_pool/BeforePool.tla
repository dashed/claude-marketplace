---- MODULE BeforePool ----
EXTENDS FiniteSets, Integers

\* Distributed resource accounting ("before" design):
\* Callers track a shared `in_use` counter separately from per-worker execution state.
\*
\* Modeled writers per variable:
\*   worker: Init, Acquire, ReleaseNormal, CancelForgetsRelease
\*   in_use: Init, Acquire, ReleaseNormal, DoubleReleaseOnCleanup

Workers == {"w1", "w2"}
Cap == 1

VARIABLES worker, in_use
vars == <<worker, in_use>>

WorkingWorkers == {w \in Workers : worker[w] = "working"}

Init ==
    /\ worker = [w \in Workers |-> "idle"]
    /\ in_use = 0

\* Guard provenance: caller checks shared counter before starting work, then increments.
Acquire(w) ==
    /\ w \in Workers
    /\ worker[w] = "idle"
    /\ in_use < Cap
    /\ worker' = [worker EXCEPT ![w] = "working"]
    /\ in_use' = in_use + 1

\* Guard provenance: happy-path caller releases after work completes.
ReleaseNormal(w) ==
    /\ w \in Workers
    /\ worker[w] = "working"
    /\ worker' = [worker EXCEPT ![w] = "idle"]
    /\ in_use' = in_use - 1

\* Guard provenance: cancellation or early-return error path forgets to decrement `in_use`.
CancelForgetsRelease(w) ==
    /\ w \in Workers
    /\ worker[w] = "working"
    /\ worker' = [worker EXCEPT ![w] = "cancelled"]
    /\ UNCHANGED in_use

\* Guard provenance: unowned defensive cleanup / retry decrements `in_use` without a proof of permit ownership
\* (bounded below by -1 to keep the illustration chart finite and small).
DoubleReleaseOnCleanup(w) ==
    /\ w \in Workers
    /\ worker[w] # "working"
    /\ in_use > -1
    /\ in_use' = in_use - 1
    /\ UNCHANGED worker

Next ==
    \E w \in Workers :
        \/ Acquire(w)
        \/ ReleaseNormal(w)
        \/ CancelForgetsRelease(w)
        \/ DoubleReleaseOnCleanup(w)

NoUnderflow == in_use >= 0

WithinCapacity == Cardinality(WorkingWorkers) <= Cap

CounterMatchesActive == in_use = Cardinality(WorkingWorkers)

====
