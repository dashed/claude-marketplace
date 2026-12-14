"""A dst-mode simulation for pool.spock. spock test calls run(ctx) once for each seed."""


class Pool:
    def __init__(self, journal):
        self.journal = journal  # outlives a crash, as a file on disk does
        self.free, self.held = 2, 0
        for op in journal:
            self._apply(op)

    def _apply(self, op):
        if op == "reserve":
            self.free, self.held = self.free - 1, self.held + 1
        else:
            self.free, self.held = self.free + 1, self.held - 1

    def handle(self, op):
        if (op == "reserve" and self.free == 0) or (op == "release" and self.held == 0):
            return False
        self.journal.append(op)  # written before the reply
        self._apply(op)
        return True


def state(pool):
    return {"free": pool.free, "held": pool.held}


def run(ctx):
    journal = []
    pool = Pool(journal)
    ctx.init(state(pool))
    for _ in range(ctx.steps):
        if ctx.chance(ctx.faults.get("crash", 0)):
            pool = Pool(journal)  # restart from the journal
            ctx.observe(state(pool))
            continue
        op = "reserve" if ctx.int(2) == 0 else "release"
        # A duplicated request reaches the pool twice; the pool has no request ids.
        copies = 2 if ctx.chance(ctx.faults.get("duplicate", 0)) else 1
        took = [pool.handle(op) for _ in range(copies)]
        if any(took):
            ctx.step(f"State::{op}", state(pool))
