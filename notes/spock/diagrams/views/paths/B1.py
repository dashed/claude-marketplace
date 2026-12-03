"""B1 canonical view: w1's status, Idle or Busy (any Busy(j))."""


def state(v):
    return "Idle" if dict(v["status"])["w1"] == "Idle" else "Busy"
