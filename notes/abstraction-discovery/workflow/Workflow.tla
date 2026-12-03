---- MODULE Workflow ----
\* Four-stage gated workflow for `abstraction-discovery`:
\*   Stage 1 (diagnose) -> early local-fix exit, or Stage 2 (specify)
\*   Stage 2 (specify)  -> anti-wrapper-accretion displacement gate -> Stage 3 (verify)
\*   Stage 3 (verify)   -> Stage 4 approval gate (`await_approval`) in default propose-first
\*                         mode, or direct Stage 4 (`enforce`) when auto_implement = TRUE
\*   Stage 4 (enforce)  -> delete displaced machinery & bind guarantees -> done_enforced,
\*                         OR blocked -> invalidate verification/approval & loop to Stage 2
\*
\* Modeled writers per variable (mapped to SKILL.md workflow gates):
\*   stage:                Init, DiagnoseNeedsAbstraction, DiagnoseLocalFix,
\*                         SpecifyCandidateWithDisplacement, VerifyPassToApproval,
\*                         VerifyPassAutoImplement, VerifyFailRevise, UserApproves,
\*                         UserStopsAtProposal, EnforceBlockedRevise, EnforceDeleteAndBind
\*   auto_implement:       Init (fixed run mode: FALSE = propose-first default, TRUE = end-to-end)
\*   symptom_warrants:     Init, DiagnoseNeedsAbstraction
\*   displaces_old:        Init, SpecifyCandidateWithDisplacement, VerifyFailRevise, EnforceBlockedRevise
\*   verified:             Init, VerifyPassToApproval, VerifyPassAutoImplement, VerifyFailRevise, EnforceBlockedRevise
\*   mutation_ok:          Init, VerifyPassToApproval, VerifyPassAutoImplement, VerifyFailRevise, EnforceBlockedRevise
\*   approved:             Init, UserApproves, EnforceBlockedRevise
\*   deleted_old:          Init, EnforceDeleteAndBind
\*   bound_and_documented: Init, EnforceDeleteAndBind

VARIABLES
    stage,
    auto_implement,
    symptom_warrants,
    displaces_old,
    verified,
    mutation_ok,
    approved,
    deleted_old,
    bound_and_documented

vars == <<
    stage,
    auto_implement,
    symptom_warrants,
    displaces_old,
    verified,
    mutation_ok,
    approved,
    deleted_old,
    bound_and_documented
>>

TerminalStages == {"done_local_fix", "done_proposal", "done_enforced"}

Stages == {
    "diagnose",
    "specify",
    "verify",
    "await_approval",
    "enforce"
} \cup TerminalStages

Init ==
    /\ stage = "diagnose"
    /\ auto_implement \in BOOLEAN
    /\ symptom_warrants = FALSE
    /\ displaces_old = FALSE
    /\ verified = FALSE
    /\ mutation_ok = FALSE
    /\ approved = FALSE
    /\ deleted_old = FALSE
    /\ bound_and_documented = FALSE

\* Guard provenance: Stage 1 trigger threshold met (SKILL.md: Diagnose & Gate).
DiagnoseNeedsAbstraction ==
    /\ stage = "diagnose"
    /\ stage' = "specify"
    /\ symptom_warrants' = TRUE
    /\ UNCHANGED <<auto_implement, displaces_old, verified, mutation_ok, approved, deleted_old, bound_and_documented>>

\* Guard provenance: Stage 1 early-exit gate when a local fix beats a new abstraction.
DiagnoseLocalFix ==
    /\ stage = "diagnose"
    /\ stage' = "done_local_fix"
    /\ UNCHANGED <<auto_implement, symptom_warrants, displaces_old, verified, mutation_ok, approved, deleted_old, bound_and_documented>>

\* Guard provenance: Stage 2 candidate accepted only with a non-empty displacement ledger.
SpecifyCandidateWithDisplacement ==
    /\ stage = "specify"
    /\ symptom_warrants
    /\ stage' = "verify"
    /\ displaces_old' = TRUE
    /\ UNCHANGED <<auto_implement, symptom_warrants, verified, mutation_ok, approved, deleted_old, bound_and_documented>>

\* Guard provenance: Stage 2 anti-wrapper-accretion gate refuses zero-displacement wrappers.
RejectNoDisplacement ==
    /\ stage = "specify"
    /\ ~displaces_old
    /\ UNCHANGED vars

\* Guard provenance: Stage 3 safety + mutation checks pass; default propose-first mode awaits approval.
VerifyPassToApproval ==
    /\ stage = "verify"
    /\ ~auto_implement
    /\ displaces_old
    /\ stage' = "await_approval"
    /\ verified' = TRUE
    /\ mutation_ok' = TRUE
    /\ UNCHANGED <<auto_implement, symptom_warrants, displaces_old, approved, deleted_old, bound_and_documented>>

\* Guard provenance: Stage 3 safety + mutation checks pass when user requested end-to-end edits.
VerifyPassAutoImplement ==
    /\ stage = "verify"
    /\ auto_implement
    /\ displaces_old
    /\ stage' = "enforce"
    /\ verified' = TRUE
    /\ mutation_ok' = TRUE
    /\ UNCHANGED <<auto_implement, symptom_warrants, displaces_old, approved, deleted_old, bound_and_documented>>

\* Guard provenance: Stage 3 counterexample, unreached deep CTI, or surviving mutant forces redesign.
VerifyFailRevise ==
    /\ stage = "verify"
    /\ stage' = "specify"
    /\ displaces_old' = FALSE
    /\ verified' = FALSE
    /\ mutation_ok' = FALSE
    /\ UNCHANGED <<auto_implement, symptom_warrants, approved, deleted_old, bound_and_documented>>

\* Guard provenance: user approves verified proposal before any production edits.
UserApproves ==
    /\ stage = "await_approval"
    /\ verified
    /\ mutation_ok
    /\ stage' = "enforce"
    /\ approved' = TRUE
    /\ UNCHANGED <<auto_implement, symptom_warrants, displaces_old, verified, mutation_ok, deleted_old, bound_and_documented>>

\* Guard provenance: user accepts proposal hand-off without immediate implementation.
UserStopsAtProposal ==
    /\ stage = "await_approval"
    /\ stage' = "done_proposal"
    /\ UNCHANGED <<auto_implement, symptom_warrants, displaces_old, verified, mutation_ok, approved, deleted_old, bound_and_documented>>

\* Guard provenance: implementation hit an unexpected constraint -> invalidate stale checks & approval.
EnforceBlockedRevise ==
    /\ stage = "enforce"
    /\ stage' = "specify"
    /\ displaces_old' = FALSE
    /\ verified' = FALSE
    /\ mutation_ok' = FALSE
    /\ approved' = FALSE
    /\ UNCHANGED <<auto_implement, symptom_warrants, deleted_old, bound_and_documented>>

\* Guard provenance: Stage 4 completes only after deleting old paths and binding code + guarantee ledger.
EnforceDeleteAndBind ==
    /\ stage = "enforce"
    /\ verified
    /\ mutation_ok
    /\ (auto_implement \/ approved)
    /\ stage' = "done_enforced"
    /\ deleted_old' = TRUE
    /\ bound_and_documented' = TRUE
    /\ UNCHANGED <<auto_implement, symptom_warrants, displaces_old, verified, mutation_ok, approved>>

\* Intentional terminal stutter so valid end states do not violate NoDeadlock.
Done ==
    /\ stage \in TerminalStages
    /\ UNCHANGED vars

Next ==
    \/ DiagnoseNeedsAbstraction
    \/ DiagnoseLocalFix
    \/ SpecifyCandidateWithDisplacement
    \/ RejectNoDisplacement
    \/ VerifyPassToApproval
    \/ VerifyPassAutoImplement
    \/ VerifyFailRevise
    \/ UserApproves
    \/ UserStopsAtProposal
    \/ EnforceBlockedRevise
    \/ EnforceDeleteAndBind
    \/ Done

TypeOK ==
    /\ stage \in Stages
    /\ auto_implement \in BOOLEAN
    /\ symptom_warrants \in BOOLEAN
    /\ displaces_old \in BOOLEAN
    /\ verified \in BOOLEAN
    /\ mutation_ok \in BOOLEAN
    /\ approved \in BOOLEAN
    /\ deleted_old \in BOOLEAN
    /\ bound_and_documented \in BOOLEAN

NoWrapperAccretion ==
    stage \in {"verify", "await_approval", "enforce", "done_proposal", "done_enforced"} => displaces_old

NoUnverifiedEnforce ==
    stage \in {"enforce", "done_enforced"} => (verified /\ mutation_ok)

NoUnapprovedEditInDefaultMode ==
    (~auto_implement /\ stage \in {"enforce", "done_enforced"}) => approved

EnforcedMeansDeletedAndBound ==
    stage = "done_enforced" => (deleted_old /\ bound_and_documented)

====
