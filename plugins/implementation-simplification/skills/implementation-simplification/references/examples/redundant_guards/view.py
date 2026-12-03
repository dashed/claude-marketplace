def state(v):
    q = len(v["queued"])
    r = len(v["running"])
    d = len(v["done"])
    if r == 0 and d == 0:
        return "All jobs wait in the queue"
    if q == 0 and r == 0:
        return "All jobs have completed dispatch"
    return f"{q} queued, {r} active on workers, {d} completed"


def step(action, from_, to):
    if action == "Assign":
        return "an idle worker accepts a queued job"
    if action == "Complete":
        return "a worker completes its active job"
    if action == "Finish":
        return "dispatch stays idle after all jobs finish"
    return action


title = "Bounded job dispatcher: probing redundant guards and shadow state"
