---- MODULE Ticket ----
\* The TLA+ twin of ticket.spock: a child change waits in a merge queue for its parent. The
\* provider publishes each fact on its own; the adapter's polls are the decisions under test.
\* Each poll action is named after the situation it polls in, which only the facts decide.
EXTENDS Integers

CONSTANTS MaxTip, MaxHead, DropMidRebase, EndOnAnyChange, PushOnlyWhenBehind

OnParent == -1

VARIABLES parent, base, head, head_on, review, target, withdrawn, ticket, wait_head, wait_target

facts == <<parent, base, head, head_on, review, target, withdrawn>>
decisions == <<ticket, wait_head, wait_target>>
vars == <<facts, decisions>>

TypeOK ==
    /\ parent \in {"Open", "Merged"}
    /\ base \in {"ParentBranch", "Main"}
    /\ head \in 0..MaxHead /\ review \in 0..MaxHead
    /\ head_on \in OnParent..MaxTip /\ target \in 0..MaxTip
    /\ withdrawn \in BOOLEAN
    /\ ticket \in {"Waiting", "Admitted", "Gone"}
    /\ wait_head \in 0..MaxHead /\ wait_target \in 0..MaxTip

\* A reviewed child waits for its open parent.
Init ==
    /\ parent = "Open" /\ base = "ParentBranch" /\ head = 0 /\ head_on = OnParent
    /\ review = 0 /\ target = 0 /\ withdrawn = FALSE
    /\ ticket = "Waiting" /\ wait_head = 0 /\ wait_target = 0

\* The provider: each step publishes one field.

MergeParent ==
    /\ parent = "Open" /\ target < MaxTip
    /\ parent' = "Merged" /\ target' = target + 1
    /\ UNCHANGED <<base, head, head_on, review, withdrawn, decisions>>

Retarget ==
    /\ parent = "Merged" /\ base = "ParentBranch"
    /\ base' = "Main"
    /\ UNCHANGED <<parent, head, head_on, review, target, withdrawn, decisions>>

\* A new head commit, built on Main's current tip: a rebase, or an amend during review.
\* PushOnlyWhenBehind is TRUE only in TicketProgress.cfg (see ticket.spock's `progress`).
PushHead ==
    /\ parent = "Merged" /\ (PushOnlyWhenBehind => head_on # target) /\ head < MaxHead
    /\ head' = head + 1 /\ head_on' = target
    /\ UNCHANGED <<parent, base, review, target, withdrawn, decisions>>

\* An unrelated commit lands on Main.
AdvanceTarget ==
    /\ parent = "Merged" /\ target < MaxTip
    /\ target' = target + 1
    /\ UNCHANGED <<parent, base, head, head_on, review, withdrawn, decisions>>

Approve ==
    /\ review # head
    /\ review' = head
    /\ UNCHANGED <<parent, base, head, head_on, target, withdrawn, decisions>>

Withdraw ==
    /\ ~withdrawn
    /\ withdrawn' = TRUE
    /\ UNCHANGED <<parent, base, head, head_on, review, target, decisions>>

\* The adapter.

Situation ==
    IF withdrawn THEN "Withdrawn"
    ELSE IF parent = "Open" THEN "ParentOpen"
    ELSE IF base = "ParentBranch" \/ head_on = OnParent THEN "MidRebase"
    ELSE IF review # head THEN "ReviewPending"
    ELSE IF head_on # target THEN "BaseStale"
    ELSE "Ready"

\* The wait follows the child's head, and records Main's tip when it moved.
BoundTarget == IF head = wait_head THEN wait_target ELSE target
Bind == wait_head' = head /\ wait_target' = BoundTarget

\* The old adapter ends a wait when Main moved since the wait began.
Keep == Bind /\ ticket' = IF EndOnAnyChange /\ BoundTarget # target THEN "Gone" ELSE "Waiting"

Polling(s) == ticket = "Waiting" /\ Situation = s /\ UNCHANGED facts

PollWithdrawn == Polling("Withdrawn") /\ ticket' = "Gone" /\ UNCHANGED <<wait_head, wait_target>>
PollParentOpen == Polling("ParentOpen") /\ Bind /\ UNCHANGED ticket
PollMidRebase ==
    /\ Polling("MidRebase")
    /\ IF DropMidRebase /\ base = "ParentBranch"
       THEN ticket' = "Gone" /\ UNCHANGED <<wait_head, wait_target>>
       ELSE Keep
PollReviewPending == Polling("ReviewPending") /\ Keep
PollBaseStale == Polling("BaseStale") /\ Keep
PollReady == Polling("Ready") /\ Bind /\ ticket' = "Admitted"

Poll ==
    \/ PollWithdrawn \/ PollParentOpen \/ PollMidRebase
    \/ PollReviewPending \/ PollBaseStale \/ PollReady

Next ==
    \/ MergeParent \/ Retarget \/ PushHead \/ AdvanceTarget \/ Approve \/ Withdraw
    \/ Poll

Spec == Init /\ [][Next]_vars

\* The provider finishes what it starts, and the adapter keeps polling.
FairSpec ==
    /\ Spec
    /\ WF_vars(MergeParent) /\ WF_vars(Retarget) /\ WF_vars(PushHead)
    /\ WF_vars(Approve) /\ WF_vars(Poll)

\* The queue never loses a request that is still live.
LiveRequestKept == ticket = "Gone" => withdrawn

\* Admission needs a review of the current head, built on Main's current tip.
AdmitsReviewedCurrent ==
    [][(ticket = "Waiting" /\ ticket' = "Admitted")
        => (review' = head' /\ head_on' = target' /\ base' = "Main" /\ ~withdrawn')]_vars

\* The in-between states that the old generator never polled in. `statechart --witness` gives
\* a shortest path to each, to replay at the adapter boundary.
MidRebasePoll == ticket = "Waiting" /\ Situation = "MidRebase"
BaseStalePoll == ticket = "Waiting" /\ Situation = "BaseStale"

\* A live request is eventually admitted, unless its author withdraws it.
Decided == (ticket = "Waiting") ~> (ticket = "Admitted" \/ withdrawn)
====
