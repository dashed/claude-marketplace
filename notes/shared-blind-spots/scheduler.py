"""The code under test for seats.spock: a classifier and a scheduler for a merge queue's seats.

`Scheduler.tick` decides, once per tick, whether a waiting request takes a free seat.
The variants are the corrected scheduler and three defective ones:

- `file_level`: the classifier blocks a request that shares a generated file with a running
  job, though it edits a different entry (over-conservative);
- `refuse_all`: the scheduler admits nothing;
- `ignore_review`: the scheduler admits a request whose fresh review hasn't arrived.
"""

from __future__ import annotations

from oracle import Change

VARIANTS = ("fixed", "file_level", "refuse_all", "ignore_review")


class Scheduler:
    def __init__(self, changes: dict[int, Change], seats: int, variant: str = "fixed") -> None:
        self.changes = changes
        self.seats = seats
        self.variant = variant

    def blocked(self, r: int, running: set[int]) -> bool:
        """The classifier: whether a running job blocks request `r`."""
        if self.variant == "file_level":
            return any(set(self.changes[r]) & set(self.changes[j]) for j in running)
        return any(_entries(self.changes[r]) & _entries(self.changes[j]) for j in running)

    def tick(self, queue: dict[str, set[int]]) -> int | None:
        """The request that takes a seat now, or None."""
        if self.variant == "refuse_all" or len(queue["running"]) >= self.seats:
            return None
        for r in sorted(queue["waiting"]):
            if r in queue["cancelled"] or r in queue["expired"]:
                continue
            if r not in queue["reviewed"] and self.variant != "ignore_review":
                continue
            if not self.blocked(r, queue["running"]):
                return r
        return None


def _entries(change: Change) -> set[tuple[str, str]]:
    return {(file, entry) for file, entries in change.items() for entry in entries}
