RM = {"Working": 0, "Prepared": 1, "Committed": 2, "Aborted": 3}


def value(s):
    tm = s["tm_state"]
    t = 0 if tm == "Init" else (10 if tm["Done"]["committed"] else 20)
    return str(t + RM[dict(s["rm_state"])["r1"]])
