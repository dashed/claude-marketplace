---- MODULE BeforeDispatch ----
EXTENDS FiniteSets, Integers

\* Bounded job dispatcher ("before" design) with redundant defensive guards and derived shadow state:
\* `active_jobs` mirrors `{j : \E w \in Workers : <<w, j>> \in running}`.
\* `Complete` checks two defensive guards (`Assume_GuardNotDone`, `Assume_GuardActiveShadow`)
\* that are already implied by `<<w, j>> \in running`.
\* `Assign` checks `Assume_GuardWorkerIdle`, which IS load-bearing (`OneJobPerWorker`).
\*
\* Modeled writers per variable:
\*   queued:      Init, Assign
\*   running:     Init, Assign, Complete
\*   done:        Init, Complete
\*   active_jobs: Init, Assign, Complete

Workers == {"w1", "w2"}
Jobs == {"j1", "j2"}

VARIABLES queued, running, done, active_jobs
vars == <<queued, running, done, active_jobs>>

RunningJobs == {p[2] : p \in running}

\* Suspect guard G1 (candidate for deletion): checking job is not already done before completion.
Assume_GuardNotDone(j) == j \notin done

\* Suspect guard G2 (candidate for deletion): checking derived `active_jobs` shadow set before completion.
Assume_GuardActiveShadow(j) == j \in active_jobs

\* Guard G3 (load-bearing): ensuring worker `w` has no job currently in `running`.
Assume_GuardWorkerIdle(w) == \A j2 \in Jobs : <<w, j2>> \notin running

Init ==
    /\ queued = Jobs
    /\ running = {}
    /\ done = {}
    /\ active_jobs = {}

\* Guard provenance: Assign(w, j) requires job in `queued` and worker idle (`Assume_GuardWorkerIdle`).
Assign(w, j) ==
    /\ w \in Workers
    /\ j \in queued
    /\ Assume_GuardWorkerIdle(w)
    /\ queued' = queued \ {j}
    /\ running' = running \cup {<<w, j>>}
    /\ active_jobs' = active_jobs \cup {j}
    /\ UNCHANGED done

\* Guard provenance: Complete(w, j) requires `<<w, j>> \in running` plus defensive checks G1 and G2.
Complete(w, j) ==
    /\ w \in Workers
    /\ j \in Jobs
    /\ <<w, j>> \in running
    /\ Assume_GuardNotDone(j)
    /\ Assume_GuardActiveShadow(j)
    /\ running' = running \ {<<w, j>>}
    /\ active_jobs' = active_jobs \ {j}
    /\ done' = done \cup {j}
    /\ UNCHANGED queued

\* Terminal stutter once every queued and running job has finished.
Finish ==
    /\ queued = {}
    /\ running = {}
    /\ UNCHANGED vars

Next ==
    \/ \E w \in Workers, j \in Jobs : Assign(w, j) \/ Complete(w, j)
    \/ Finish

PhasesDisjoint ==
    /\ queued \cap RunningJobs = {}
    /\ queued \cap done = {}
    /\ RunningJobs \cap done = {}

ShadowMatchesRunning ==
    active_jobs = RunningJobs

OneJobPerWorker ==
    \A w \in Workers, j1 \in Jobs, j2 \in Jobs :
        (<<w, j1>> \in running /\ <<w, j2>> \in running) => j1 = j2

OneWorkerPerJob ==
    \A w1 \in Workers, w2 \in Workers, j \in Jobs :
        (<<w1, j>> \in running /\ <<w2, j>> \in running) => w1 = w2

AllFinishedWitness == queued = {} /\ running = {} /\ Cardinality(done) = Cardinality(Jobs)

====
