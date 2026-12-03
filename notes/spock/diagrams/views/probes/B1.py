def value(s):
    return "0" if dict(s["status"])["w1"] == "Idle" else "1"
