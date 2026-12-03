_STAGE = {
    "diagnose": "The agent diagnoses symptoms and models baseline behavior",
    "specify": "The agent specifies the contract and displacement ledger",
    "verify": "The agent verifies candidates and runs mutation checks",
    "await_approval": "The agent waits for user approval before editing code",
    "enforce": "The agent implements the abstraction and removes old code",
    "done_local_fix": "A local fix finishes without adding an abstraction",
    "done_proposal": "The verified proposal ends without editing code",
    "done_enforced": "Old machinery is deleted and guarantees are bound",
}

_STEPS = {
    "DiagnoseNeedsAbstraction": "recurring symptoms justify an abstraction",
    "DiagnoseLocalFix": "a local fix beats a new abstraction",
    "SpecifyCandidateWithDisplacement": "the agent pairs a candidate with deletions",
    "RejectNoDisplacement": "a zero-displacement wrapper is refused",
    "VerifyPassToApproval": "checks and mutations pass before editing code",
    "VerifyPassAutoImplement": "checks pass with end-to-end mode enabled",
    "VerifyFailRevise": "a counterexample or live mutant forces redesign",
    "UserApproves": "you approve implementing the verified abstraction",
    "UserStopsAtProposal": "you accept the verified proposal without edits",
    "EnforceBlockedRevise": "an enforcement blocker invalidates approval for redesign",
    "EnforceDeleteAndBind": "old paths are removed and guarantees are bound",
    "Done": "the workflow stays finished",
}

_GROUPS = {
    "diagnose": "Discovery",
    "specify": "Design",
    "verify": "Verification",
    "await_approval": "Approval",
    "enforce": "Enforcement",
    "done_local_fix": "Done",
    "done_proposal": "Done",
    "done_enforced": "Done",
}

colors = {
    "Discovery": "blue",
    "Design": "purple",
    "Verification": "orange",
    "Approval": "yellow",
    "Enforcement": "teal",
    "Done": "tan",
}


def state(v):
    return _STAGE[v["stage"]]


def step(action, from_, to):
    return _STEPS.get(action, action)


def group(v):
    return _GROUPS[v["stage"]]


title = "abstraction-discovery: 4-stage gated workflow"
