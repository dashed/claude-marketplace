def state(v):
    w1 = v["worker"]["w1"]
    w2 = v["worker"]["w2"]
    active = sum(1 for st in (w1, w2) if st == "working")
    canc = sum(1 for st in (w1, w2) if st == "cancelled")
    return f"{active} working and {canc} cancelled with counter at {v['in_use']}"


def step(action, from_, to):
    if action == "Acquire":
        return "a worker acquires a slot using the counter"
    if action == "ReleaseNormal":
        return "a worker finishes and decrements the counter"
    if action == "CancelForgetsRelease":
        return "cancellation stops a worker without releasing the counter"
    if action == "DoubleReleaseOnCleanup":
        return "unowned cleanup decrements the counter anyway"
    return action


title = "Distributed resource counter: cancellation leaks, underflow, and capacity breach"
