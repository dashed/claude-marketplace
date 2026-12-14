"""The `spock test` driver for ticket.spock: spock picks every step, one field at a time.

Run by the `test` blocks in ticket.spock (`mode = drive`). A provider step publishes one
field of the fake provider; a `poll_*` step polls the adapter, whatever its situation, and
the state sent back is read from the provider and the adapter, not from the model.
Pass `--old` to drive the adapter before the fix.
"""

from __future__ import annotations

import json
import sys

from adapter import ADAPTERS, Provider


def main() -> None:
    variant = "old" if "--old" in sys.argv[1:] else "fixed"
    provider, adapter = Provider(), ADAPTERS[variant]()
    for line in sys.stdin:
        msg = json.loads(line)
        if msg["op"] == "quit":
            return
        outcome = "took"
        if msg["op"] == "reset":
            provider, adapter = Provider(), ADAPTERS[variant]()
        else:
            step = msg["action"].split("::")[-1]
            if step.startswith("poll"):
                adapter.poll(provider.snapshot())
            elif provider.enabled(step):
                provider.publish(step)
            else:
                outcome = "refused"
        state = {**provider.snapshot(), **adapter.decisions()}
        print(json.dumps({"outcome": outcome, "state": state}), flush=True)


if __name__ == "__main__":
    main()
