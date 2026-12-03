"""B3 canonical view: TM:<Init or Committed or Aborted>/r1:<RMState>."""


def state(v):
    tm = v["tm_state"]
    tm = "Init" if tm == "Init" else ("Committed" if tm["Done"]["committed"] else "Aborted")
    return f"TM:{tm}/r1:{dict(v['rm_state'])['r1']}"
