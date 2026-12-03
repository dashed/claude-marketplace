"""B1 canonical view: w1's status, Idle or Busy (any Busy(j))."""

title = "Jobs (twin of jobs.spock finishes): worker w1"


def state(v):
    return "Idle" if v["status"]["w1"] == "Idle" else "Busy"


def step(action, from_, to):
    # statechart passes the action name without its arguments, so find the worker that moved.
    who = [w for w in from_["status"] if from_["status"][w] != to["status"][w]][0]
    return {"Take": f"{who} takes a job from the pool", "Finish": f"{who} finishes its job"}[action]
