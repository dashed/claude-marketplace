---------------------------- MODULE JobsTwin ----------------------------
\* TLA+ twin of bench/jobs.spock, model `finishes`.
\* Workers take jobs from a pool and finish them.
EXTENDS Naturals, FiniteSets

CONSTANTS Worker, JOBS, Idle   \* Idle: a model value, spock's Status::Idle

VARIABLES todo, status, done
vars == <<todo, status, done>>

Job == 0..(JOBS - 1)              \* spock: type Job = 0..JOBS
Busy(j) == [busy |-> j]           \* spock: Status::Busy(Job)
Status == {Idle} \cup {Busy(j) : j \in Job}

\* spock checks the ranges of its field types on every state.
TypeOK == /\ todo \subseteq Job
          /\ done \subseteq Job
          /\ status \in [Worker -> Status]

Init == /\ todo = Job
        /\ status = [w \in Worker |-> Idle]
        /\ done = {}

Take(w) == /\ status[w] = Idle
           /\ \E j \in todo : /\ todo' = todo \ {j}
                              /\ status' = [status EXCEPT ![w] = Busy(j)]
           /\ UNCHANGED done

\* spock: require let Busy(j) = self.status[w];
Finish(w) == \E j \in Job : /\ status[w] = Busy(j)
                            /\ status' = [status EXCEPT ![w] = Idle]
                            /\ done' = done \cup {j}
                            /\ UNCHANGED todo

Next == \E w \in Worker : Take(w) \/ Finish(w)

\* spock: fairness = [weakly_fair(|s: State| s.next())];
Spec == Init /\ [][Next]_vars /\ WF_vars(Next)

\* spock: eventually(|s: State| s.done.len() == JOBS)
AllDone == <>(Cardinality(done) = JOBS)
=============================================================================
