"""A drive-mode driver for pool.spock: the real pool, behind spock test's JSON protocol."""

import json
import sys

LEAK = "--bug-leak" in sys.argv
OVERBOOK = "--bug-overbook" in sys.argv


class Pool:
    def __init__(self, slots):
        self.free = slots
        self.held = 0

    def reserve(self):
        if self.free == 0 and not OVERBOOK:
            raise ValueError("no free unit")
        self.free -= 1
        self.held += 1

    def release(self):
        if self.held == 0:
            raise ValueError("nothing held")
        self.held -= 1
        if not LEAK:
            self.free += 1


def state(pool):
    return {"free": pool.free, "held": pool.held}


pool = Pool(2)
for line in sys.stdin:
    msg = json.loads(line)
    op = msg["op"]
    if op == "quit":
        break
    if op == "reset":
        pool = Pool(2)
        reply = {"state": state(pool)}
    elif op == "step":
        name = msg["action"].split("::")[-1]  # "State::reserve" -> "reserve"
        try:
            getattr(pool, name)()
            reply = {"outcome": "took", "state": state(pool)}
        except ValueError:
            reply = {"outcome": "refused", "state": state(pool)}
    else:
        reply = {"error": f"unknown op {op}"}
    print(json.dumps(reply), flush=True)
