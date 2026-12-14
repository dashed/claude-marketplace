"""The code under test: a merge queue's adapter for a child change that waits for its parent.

The provider publishes each fact about the two changes on its own. The adapter polls a
snapshot of those facts and decides what happens to the child's ticket. `OldAdapter` has the
two defects from issue #9; `Adapter` is the corrected one.
"""

from __future__ import annotations

import dataclasses

ON_PARENT = -1
WAITING, ADMITTED, GONE = "Waiting", "Admitted", "Gone"

Snapshot = dict[str, object]


@dataclasses.dataclass
class Provider:
    """A fake code host. Each step publishes one field, as the real provider can."""

    max_tip: int = 3
    max_head: int = 3
    push_only_when_behind: bool = False
    parent: str = "Open"
    base: str = "ParentBranch"
    head: int = 0
    head_on: int = ON_PARENT
    review: int = 0
    target: int = 0
    withdrawn: bool = False

    def enabled(self, step: str) -> bool:
        merged = self.parent == "Merged"
        return {
            "merge_parent": not merged and self.target < self.max_tip,
            "retarget": merged and self.base == "ParentBranch",
            "push_head": merged
            and (self.head_on != self.target or not self.push_only_when_behind)
            and self.head < self.max_head,
            "advance_target": merged and self.target < self.max_tip,
            "approve": self.review != self.head,
            "withdraw": not self.withdrawn,
        }[step]

    def publish(self, step: str) -> None:
        if not self.enabled(step):
            raise ValueError(f"the provider can't {step} now")
        if step == "merge_parent":
            self.parent, self.target = "Merged", self.target + 1
        elif step == "retarget":
            self.base = "Main"
        elif step == "push_head":
            self.head, self.head_on = self.head + 1, self.target
        elif step == "advance_target":
            self.target += 1
        elif step == "approve":
            self.review = self.head
        else:
            self.withdrawn = True

    def snapshot(self) -> Snapshot:
        return {
            "parent": self.parent,
            "base": self.base,
            "head": self.head,
            "head_on": self.head_on,
            "review": self.review,
            "target": self.target,
            "withdrawn": self.withdrawn,
        }


class Adapter:
    """The corrected adapter."""

    def __init__(self) -> None:
        self.ticket = WAITING
        self.wait_head = 0
        self.wait_target = 0

    def poll(self, snap: Snapshot) -> None:
        if self.ticket != WAITING:
            return
        if snap["withdrawn"]:
            self.ticket = GONE
            return
        # The wait belongs to the child: follow its head, whatever else moved.
        if snap["head"] != self.wait_head:
            self.wait_head, self.wait_target = snap["head"], snap["target"]
        if snap["parent"] == "Merged" and _ready(snap):
            self.ticket = ADMITTED

    def decisions(self) -> dict[str, object]:
        return {"ticket": self.ticket, "wait_head": self.wait_head, "wait_target": self.wait_target}


class OldAdapter(Adapter):
    """The adapter before the fix."""

    def poll(self, snap: Snapshot) -> None:
        if self.ticket != WAITING:
            return
        if snap["withdrawn"]:
            self.ticket = GONE
            return
        if snap["parent"] == "Merged" and snap["base"] == "ParentBranch":
            # No open parent, and no child targets Main: the ticket looks orphaned.
            self.ticket = GONE
            return
        if snap["head"] != self.wait_head:
            self.wait_head, self.wait_target = snap["head"], snap["target"]
        elif snap["parent"] == "Merged" and not _ready(snap) and snap["target"] != self.wait_target:
            # The snapshot that the wait started from changed, so the wait is over.
            self.ticket = GONE
            return
        if snap["parent"] == "Merged" and _ready(snap):
            self.ticket = ADMITTED


def _ready(snap: Snapshot) -> bool:
    """A review covers the head, and the head is built on Main's current tip."""
    return (
        snap["base"] == "Main"
        and snap["review"] == snap["head"]
        and snap["head_on"] == snap["target"]
    )


ADAPTERS = {"fixed": Adapter, "old": OldAdapter}
